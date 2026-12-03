"""Resumable, rate-limit-aware slow backfill for YouTube VOD metadata."""

from __future__ import annotations

import argparse
import json
import logging
import random
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

import yaml

from valorant_vod_db.collector import detect_non_ranked_mode, load_sources, split_multi_match_video
from valorant_vod_db.db import export_confirmed_videos, get_existing_video_ids, upsert_videos
from valorant_vod_db.identifier import identify_videos

logger = logging.getLogger("vod_db_slow_backfill")

JST = timezone(timedelta(hours=9))

_RATE_LIMIT_PATTERNS = (
    "429",
    "too many requests",
    "sign in to confirm",
    "not a bot",
    "captcha",
    "verify you are human",
    "automated requests",
)

# Backoff schedule: (wait_seconds, (min_interval_sec, max_interval_sec))
BACKOFF_SCHEDULE: dict[int, tuple[float, tuple[float, float]]] = {
    1: (600.0, (20.0, 40.0)),
    2: (1200.0, (45.0, 75.0)),
}
MAX_RATE_LIMIT_HITS = 3
DEFAULT_INTERVAL_RANGE = (5.0, 10.0)


def is_rate_limit_or_antibot(text: str) -> bool:
    """Return True if output text indicates HTTP 429 or an anti-bot challenge."""
    lowered = (text or "").lower()
    return any(pat in lowered for pat in _RATE_LIMIT_PATTERNS)


def _normalize_upload_date(upload_date: str | None) -> str:
    raw = (upload_date or "").strip()
    if len(raw) == 8 and raw.isdigit():
        return f"{raw[:4]}-{raw[4:6]}-{raw[6:8]}"
    return raw or "unknown"


def _parse_raw_video(raw: dict[str, Any], channel: dict[str, Any]) -> dict[str, Any] | None:
    video_id = raw.get("id")
    if not video_id:
        return None
    thumbnail_url = raw.get("thumbnail") or ""
    if not thumbnail_url and raw.get("thumbnails"):
        thumbnail_url = raw["thumbnails"][-1].get("url", "")
    return {
        "video_id": video_id,
        "url": raw.get("webpage_url") or f"https://www.youtube.com/watch?v={video_id}",
        "title": raw.get("title") or "",
        "description": raw.get("description") or "",
        "duration": raw.get("duration"),
        "chapters": raw.get("chapters") or [],
        "channel": raw.get("channel") or channel["name"],
        "channel_id": channel["id"],
        "channel_rank_tier": channel.get("rank_tier", "Immortal+"),
        "channel_fixed_player": channel.get("fixed_player"),
        "published_at": _normalize_upload_date(raw.get("upload_date")),
        "thumbnail_url": thumbnail_url,
        "views": int(raw.get("view_count") or 0),
    }


def scan_channel_flat_playlist(
    channel: dict[str, Any],
    limit: int = 100,
    runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
) -> tuple[list[dict[str, Any]], bool, str]:
    """Scan a single channel with yt-dlp --flat-playlist --dump-json."""
    cmd = [
        "yt-dlp",
        "--flat-playlist",
        "--dump-json",
        "--ignore-errors",
        "--no-warnings",
        "--playlist-end",
        str(limit),
        channel["url"],
    ]
    proc = runner(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    combined_err = f"{proc.stderr or ''}\n{proc.stdout or ''}"
    if is_rate_limit_or_antibot(proc.stderr or ""):
        return [], True, (proc.stderr or "").strip()[:300]

    items: list[dict[str, Any]] = []
    for line in (proc.stdout or "").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            raw = json.loads(line)
        except json.JSONDecodeError:
            continue
        vid = raw.get("id")
        if not vid:
            continue
        url = raw.get("webpage_url") or raw.get("url") or f"https://www.youtube.com/watch?v={vid}"
        if not str(url).startswith("http"):
            url = f"https://www.youtube.com/watch?v={vid}"
        items.append(
            {
                "video_id": vid,
                "channel": channel["name"],
                "channel_id": channel["id"],
                "channel_rank_tier": channel.get("rank_tier", "Immortal+"),
                "channel_fixed_player": channel.get("fixed_player"),
                "title": raw.get("title") or "",
                "url": url,
                "status": "pending",
                "attempts": 0,
                "failure_reason": "",
            }
        )

    if not items and proc.returncode != 0:
        if is_rate_limit_or_antibot(combined_err):
            return [], True, (proc.stderr or "").strip()[:300]
        return [], False, (proc.stderr or f"exit_code_{proc.returncode}").strip()[:300]

    return items, False, ""


def _save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def build_candidate_queue(
    sources_path: Path,
    db_path: Path,
    queue_path: Path,
    per_channel: int = 100,
    channel_delay_range: tuple[float, float] = (2.0, 4.0),
    sleep_fn: Callable[[float], None] = time.sleep,
    rng: Callable[[float, float], float] = random.uniform,
    scanner: Callable[..., tuple[list[dict[str, Any]], bool, str]] = scan_channel_flat_playlist,
) -> dict[str, Any]:
    """Build or resume a flat-playlist candidate queue across all channels serially."""
    channels = load_sources(sources_path)
    existing_ids = get_existing_video_ids(db_path)

    queue_data = _load_json(
        queue_path,
        {
            "scanned_channel_ids": [],
            "total_scanned": 0,
            "candidates": [],
            "scan_errors": [],
        },
    )
    scanned_ids: set[str] = set(queue_data.get("scanned_channel_ids", []))
    seen_video_ids: set[str] = {c["video_id"] for c in queue_data.get("candidates", [])}
    per_channel_lists: dict[str, list[dict[str, Any]]] = {}

    for idx, ch in enumerate(channels):
        ch_id = ch["id"]
        if ch_id in scanned_ids:
            continue
        if idx > 0 and scanned_ids:
            delay = rng(*channel_delay_range)
            if delay > 0:
                sleep_fn(delay)

        items, rate_limited, err = scanner(ch, limit=per_channel)
        queue_data["total_scanned"] += len(items)
        if rate_limited:
            queue_data["scan_errors"].append(
                {"channel_id": ch_id, "error": err, "rate_limited": True}
            )
            _save_json(queue_path, queue_data)
            logger.warning("Rate limit during flat-playlist scan on %s: %s", ch_id, err)
            break
        if err:
            queue_data["scan_errors"].append(
                {"channel_id": ch_id, "error": err, "rate_limited": False}
            )

        ch_filtered: list[dict[str, Any]] = []
        for item in items:
            vid = item["video_id"]
            if vid in existing_ids or vid in seen_video_ids:
                continue
            seen_video_ids.add(vid)
            ch_filtered.append(item)

        per_channel_lists[ch_id] = ch_filtered
        scanned_ids.add(ch_id)
        queue_data["scanned_channel_ids"] = sorted(scanned_ids)
        logger.info(
            "Scanned %s (%d/%d): %d raw, %d new candidates",
            ch["name"],
            len(scanned_ids),
            len(channels),
            len(items),
            len(ch_filtered),
        )

    # Interleave newly scanned candidates round-robin so newest items across channels come first
    if per_channel_lists:
        ordered_keys = [ch["id"] for ch in channels if ch["id"] in per_channel_lists]
        max_len = max((len(v) for v in per_channel_lists.values()), default=0)
        new_candidates: list[dict[str, Any]] = []
        for i in range(max_len):
            for k in ordered_keys:
                lst = per_channel_lists[k]
                if i < len(lst):
                    new_candidates.append(lst[i])
        queue_data["candidates"].extend(new_candidates)
        _save_json(queue_path, queue_data)

    return {
        "channels_total": len(channels),
        "channels_scanned": len(queue_data["scanned_channel_ids"]),
        "total_scanned": queue_data["total_scanned"],
        "candidates_total": len(queue_data["candidates"]),
        "scan_errors": queue_data["scan_errors"],
    }


def fetch_single_video_metadata(
    candidate: dict[str, Any],
    runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
) -> tuple[dict[str, Any] | None, bool, str]:
    """Fetch full metadata for a single YouTube video via yt-dlp --skip-download --dump-json."""
    cmd = [
        "yt-dlp",
        "--skip-download",
        "--dump-json",
        "--no-warnings",
        candidate["url"],
    ]
    try:
        proc = runner(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        )
    except subprocess.TimeoutExpired:
        return None, False, "timeout"
    except Exception as exc:
        return None, False, f"exec_error:{exc}"

    stderr_text = (proc.stderr or "").strip()
    if is_rate_limit_or_antibot(stderr_text):
        return None, True, stderr_text[:300]

    for line in (proc.stdout or "").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            raw = json.loads(line)
        except json.JSONDecodeError:
            continue
        channel_info = {
            "id": candidate.get("channel_id", ""),
            "name": candidate.get("channel", ""),
            "rank_tier": candidate.get("channel_rank_tier", "Immortal+"),
            "fixed_player": candidate.get("channel_fixed_player"),
        }
        parsed = _parse_raw_video(raw, channel_info)
        if parsed:
            return parsed, False, ""

    if is_rate_limit_or_antibot(proc.stdout or ""):
        return None, True, (proc.stdout or "").strip()[:300]

    err = stderr_text or f"no_metadata_exit_{proc.returncode}"
    return None, False, err[:300]


def _is_confirmed_record(video: dict[str, Any]) -> bool:
    return all(
        video.get(k) and str(video.get(k)).strip().lower() != "unknown"
        for k in ("agent", "map", "player", "patch")
    )


def process_batch_to_db(
    raw_videos: list[dict[str, Any]],
    db_path: Path,
    out_json_path: Path,
    patch_table_path: Path,
    player_handles_path: Path | None = None,
    players_path: Path = Path("players.yaml"),
    teams_path: Path = Path("teams.yaml"),
) -> dict[str, Any]:
    """Run mode exclusion, multi-match split, text identification, DB upsert, and JSON export."""
    excluded_count = 0
    split_added_count = 0
    prepared: list[dict[str, Any]] = []

    for rv in raw_videos:
        excluded, reason = detect_non_ranked_mode(rv.get("title", ""), rv.get("description", ""))
        if excluded:
            excluded_count += 1
            logger.info("Excluded %s (%s): %s", rv.get("video_id"), rv.get("title"), reason)
            continue
        splits = split_multi_match_video(rv)
        if len(splits) > 1:
            split_added_count += len(splits) - 1
        prepared.extend(splits)

    text_confirmed = 0
    text_pending = 0
    upserted = 0
    if prepared:
        enriched = identify_videos(
            prepared,
            patch_table_path=patch_table_path,
            pending_vision_path=None,
            use_ocr=False,
            player_handles_path=player_handles_path,
            players_path=players_path,
            teams_path=teams_path,
        )
        upserted = upsert_videos(db_path, enriched)
        for v in enriched:
            if _is_confirmed_record(v):
                text_confirmed += 1
            else:
                text_pending += 1

    payload = export_confirmed_videos(db_path, out_json_path)
    return {
        "raw_count": len(raw_videos),
        "excluded_count": excluded_count,
        "split_added_count": split_added_count,
        "upserted_count": upserted,
        "text_confirmed": text_confirmed,
        "text_pending": text_pending,
        "public_total": payload["total"],
    }


def _init_state(state_path: Path) -> dict[str, Any]:
    return _load_json(
        state_path,
        {
            "attempted": 0,
            "succeeded": 0,
            "failed": 0,
            "excluded": 0,
            "split_added": 0,
            "upserted": 0,
            "text_confirmed": 0,
            "text_pending": 0,
            "batches_completed": 0,
            "rate_limit_hits": 0,
            "rate_limit_events": [],
            "current_interval_range": list(DEFAULT_INTERVAL_RANGE),
            "stopped_reason": "",
            "public_total": 0,
        },
    )


def run_slow_backfill(
    queue_path: Path,
    state_path: Path,
    db_path: Path,
    out_json_path: Path,
    patch_table_path: Path,
    player_handles_path: Path | None = None,
    players_path: Path = Path("players.yaml"),
    teams_path: Path = Path("teams.yaml"),
    batch_size: int = 50,
    target_confirmed: int = 1000,
    max_attempts: int = 1,
    deadline: datetime | None = None,
    fetcher: Callable[[dict[str, Any]], tuple[dict[str, Any] | None, bool, str]] = fetch_single_video_metadata,
    sleep_fn: Callable[[float], None] = time.sleep,
    rng: Callable[[float, float], float] = random.uniform,
    now_fn: Callable[[], datetime] = lambda: datetime.now(JST),
) -> dict[str, Any]:
    """Execute resumable slow detail metadata backfill with batch saving and 429 backoff."""
    queue_data = _load_json(queue_path, {"candidates": []})
    candidates: list[dict[str, Any]] = queue_data.get("candidates", [])
    state = _init_state(state_path)

    interval_low, interval_high = state.get("current_interval_range", list(DEFAULT_INTERVAL_RANGE))
    existing_ids = get_existing_video_ids(db_path)

    # Check current public total before starting
    current_public = export_confirmed_videos(db_path, out_json_path)["total"]
    state["public_total"] = current_public
    if current_public >= target_confirmed:
        state["stopped_reason"] = "target_reached"
        _save_json(state_path, state)
        return state

    batch_raw: list[dict[str, Any]] = []

    def _flush_batch() -> int:
        nonlocal batch_raw
        if not batch_raw:
            return state["public_total"]
        res = process_batch_to_db(
            batch_raw,
            db_path=db_path,
            out_json_path=out_json_path,
            patch_table_path=patch_table_path,
            player_handles_path=player_handles_path,
            players_path=players_path,
            teams_path=teams_path,
        )
        state["excluded"] += res["excluded_count"]
        state["split_added"] += res["split_added_count"]
        state["upserted"] += res["upserted_count"]
        state["text_confirmed"] += res["text_confirmed"]
        state["text_pending"] += res["text_pending"]
        state["batches_completed"] += 1
        state["public_total"] = res["public_total"]
        batch_raw = []
        _save_json(queue_path, queue_data)
        _save_json(state_path, state)
        logger.info(
            "Batch %d saved: upserted=%d, text_confirmed=%d, text_pending=%d, public_total=%d",
            state["batches_completed"],
            res["upserted_count"],
            res["text_confirmed"],
            res["text_pending"],
            res["public_total"],
        )
        return res["public_total"]

    for cand in candidates:
        if cand.get("status") != "pending":
            continue
        if cand["video_id"] in existing_ids:
            cand["status"] = "done"
            continue

        if deadline is not None and now_fn() >= deadline:
            state["stopped_reason"] = "deadline_reached"
            break

        if state["public_total"] >= target_confirmed:
            state["stopped_reason"] = "target_reached"
            break

        while True:
            # Wait before each request
            delay = rng(interval_low, interval_high)
            if delay > 0:
                sleep_fn(delay)

            state["attempted"] += 1
            raw_video, rate_limited, err = fetcher(cand)

            if not rate_limited:
                break

            # Flush any already-fetched items in current batch immediately
            _flush_batch()
            state["rate_limit_hits"] += 1
            hit_num = state["rate_limit_hits"]
            state["rate_limit_events"].append(
                {
                    "hit": hit_num,
                    "video_id": cand["video_id"],
                    "channel": cand.get("channel", ""),
                    "error": err,
                    "timestamp": now_fn().isoformat(),
                }
            )
            logger.warning(
                "Rate limit / anti-bot hit #%d at %s (%s): %s",
                hit_num,
                cand["video_id"],
                cand.get("channel", ""),
                err,
            )
            if hit_num >= MAX_RATE_LIMIT_HITS:
                state["stopped_reason"] = "rate_limit_max_hits"
                _save_json(queue_path, queue_data)
                _save_json(state_path, state)
                return state

            wait_sec, (next_low, next_high) = BACKOFF_SCHEDULE[hit_num]
            interval_low, interval_high = next_low, next_high
            state["current_interval_range"] = [interval_low, interval_high]
            _save_json(queue_path, queue_data)
            _save_json(state_path, state)

            if deadline is not None and (now_fn() + timedelta(seconds=wait_sec)) >= deadline:
                state["stopped_reason"] = "deadline_before_backoff"
                _save_json(state_path, state)
                return state

            logger.info(
                "Sleeping %.0fs before retry #%d with interval %.0f-%.0fs",
                wait_sec,
                hit_num,
                interval_low,
                interval_high,
            )
            sleep_fn(wait_sec)

        if raw_video is None:
            cand["attempts"] = int(cand.get("attempts", 0)) + 1
            cand["failure_reason"] = err
            if cand["attempts"] >= max_attempts:
                cand["status"] = "failed"
                state["failed"] += 1
            _save_json(queue_path, queue_data)
            _save_json(state_path, state)
            continue

        cand["status"] = "done"
        cand["attempts"] = int(cand.get("attempts", 0)) + 1
        cand["failure_reason"] = ""
        state["succeeded"] += 1
        existing_ids.add(cand["video_id"])
        batch_raw.append(raw_video)

        if len(batch_raw) >= batch_size:
            public_total = _flush_batch()
            if public_total >= target_confirmed:
                state["stopped_reason"] = "target_reached"
                _save_json(state_path, state)
                return state

    # Flush remaining items in partial batch
    public_total = _flush_batch()
    if not state["stopped_reason"]:
        state["stopped_reason"] = (
            "target_reached" if public_total >= target_confirmed else "queue_exhausted"
        )
    _save_json(queue_path, queue_data)
    _save_json(state_path, state)
    return state


def main() -> None:
    parser = argparse.ArgumentParser(description="Slow resumable backfill for valorant-vod-db")
    parser.add_argument("--repo-root", type=Path, default=Path("."))
    parser.add_argument("--per-channel", type=int, default=100)
    parser.add_argument("--batch-size", type=int, default=50)
    parser.add_argument("--target-confirmed", type=int, default=1000)
    parser.add_argument("--deadline", type=str, default="2026-12-03T15:40:00+09:00")
    parser.add_argument("--scan-only", action="store_true")
    parser.add_argument("--fetch-only", action="store_true")
    args = parser.parse_args()

    root = args.repo_root.resolve()
    log_path = root / "slow_backfill.log"
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
        fh = logging.FileHandler(log_path, encoding="utf-8")
        fh.setFormatter(fmt)
        sh = logging.StreamHandler(sys.stdout)
        sh.setFormatter(fmt)
        logger.addHandler(fh)
        logger.addHandler(sh)

    queue_path = root / "slow_backfill_queue.json"
    state_path = root / "slow_backfill_state.json"
    db_path = root / "vod.db"
    out_json_path = root / "site" / "data" / "videos.json"

    if not args.fetch_only:
        scan_summary = build_candidate_queue(
            sources_path=root / "sources.yaml",
            db_path=db_path,
            queue_path=queue_path,
            per_channel=args.per_channel,
        )
        logger.info("Queue build summary: %s", scan_summary)

    if not args.scan_only:
        deadline_dt = datetime.fromisoformat(args.deadline) if args.deadline else None
        result = run_slow_backfill(
            queue_path=queue_path,
            state_path=state_path,
            db_path=db_path,
            out_json_path=out_json_path,
            patch_table_path=root / "patch_table.yaml",
            player_handles_path=root / "player_handles.yaml",
            players_path=root / "players.yaml",
            teams_path=root / "teams.yaml",
            batch_size=args.batch_size,
            target_confirmed=args.target_confirmed,
            deadline=deadline_dt,
        )
        logger.info("Slow backfill result: %s", result)


if __name__ == "__main__":
    main()
