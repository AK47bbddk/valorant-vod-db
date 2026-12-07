"""Daily auto-update script for Valorant Ranked VOD Search DB.

Fetches recent metadata from all channels in sources.yaml, filters to
unregistered videos only, applies DM/TDM exclusion and Stage 1 text
identification (including dictionary matching), updates vod.db, exports
confirmed-only videos to site/data/videos.json, and commits/pushes if changed.
"""

from __future__ import annotations

import argparse
import json
import logging
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from valorant_vod_db.collector import collect_all, detect_non_ranked_mode
from valorant_vod_db.corrections import apply_corrections_to_db, resolve_corrections_path
from valorant_vod_db.db import (
    export_confirmed_videos,
    get_existing_video_ids,
    upsert_videos,
)
from valorant_vod_db.identifier import identify_videos

REPO_ROOT = Path(__file__).resolve().parent


def setup_logging(log_path: Path) -> logging.Logger:
    logger = logging.getLogger("vod_db_update")
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
        fh = logging.FileHandler(log_path, encoding="utf-8")
        fh.setFormatter(fmt)
        sh = logging.StreamHandler(sys.stdout)
        sh.setFormatter(fmt)
        logger.addHandler(fh)
        logger.addHandler(sh)
    return logger


def _is_confirmed(video: dict[str, Any]) -> bool:
    return all(
        video.get(k) and str(video.get(k)).lower() != "unknown"
        for k in ("agent", "map", "player", "patch")
    )


def _append_pending(pending_path: Path, unconfirmed: list[dict[str, Any]]) -> int:
    if not unconfirmed:
        return 0
    existing: list[dict[str, Any]] = []
    if pending_path.exists():
        try:
            existing = json.loads(pending_path.read_text(encoding="utf-8"))
        except Exception:
            existing = []
    seen = {item.get("video_id") for item in existing if isinstance(item, dict)}
    added = 0
    for v in unconfirmed:
        if v["video_id"] not in seen:
            existing.append(
                {
                    "video_id": v["video_id"],
                    "title": v["title"],
                    "channel": v["channel"],
                    "agent": v["agent"],
                    "map": v["map"],
                    "player": v["player"],
                    "patch": v["patch"],
                    "url": v["url"],
                    "published_at": v["published_at"],
                }
            )
            seen.add(v["video_id"])
            added += 1
    if added:
        pending_path.write_text(
            json.dumps(existing, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    return added


def _git_commit_and_push(
    repo_root: Path,
    files: list[Path],
    logger: logging.Logger,
    no_push: bool = False,
) -> dict[str, Any]:
    rel_files = [str(f.relative_to(repo_root)) for f in files if f.exists()]
    if not rel_files:
        return {"committed": False, "pushed": False, "reason": "no_files"}

    diff_proc = subprocess.run(
        ["git", "status", "--porcelain", "--", *rel_files],
        cwd=repo_root,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if not diff_proc.stdout.strip():
        logger.info("No changes in %s; skipping commit and push.", ", ".join(rel_files))
        return {"committed": False, "pushed": False, "reason": "no_diff"}

    subprocess.run(["git", "add", "--", *rel_files], cwd=repo_root, check=True)
    msg = f"chore: update VOD data ({datetime.now().strftime('%Y-%m-%d %H:%M')})"
    subprocess.run(["git", "commit", "-m", msg], cwd=repo_root, check=True)
    logger.info("Committed updated data: %s", msg)

    if no_push:
        return {"committed": True, "pushed": False, "reason": "no_push_flag"}

    remote_proc = subprocess.run(
        ["git", "remote"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if not remote_proc.stdout.strip():
        logger.info("No git remote configured; commit kept locally (push skipped).")
        return {"committed": True, "pushed": False, "reason": "no_remote"}

    push_proc = subprocess.run(
        ["git", "push"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if push_proc.returncode != 0:
        logger.warning("git push failed: %s", push_proc.stderr.strip())
        return {"committed": True, "pushed": False, "reason": push_proc.stderr.strip()}

    logger.info("Pushed updated data to remote.")
    return {"committed": True, "pushed": True, "reason": "ok"}


def run_update(
    per_channel: int = 5,
    db_path: Path = REPO_ROOT / "vod.db",
    sources_path: Path = REPO_ROOT / "sources.yaml",
    patch_table_path: Path = REPO_ROOT / "patch_table.yaml",
    player_handles_path: Path = REPO_ROOT / "player_handles.yaml",
    players_path: Path = REPO_ROOT / "players.yaml",
    teams_path: Path = REPO_ROOT / "teams.yaml",
    pending_vision_path: Path = REPO_ROOT / "pending_vision.json",
    out_json_path: Path = REPO_ROOT / "site" / "data" / "videos.json",
    corrections_path: Path | None = None,
    no_push: bool = False,
) -> dict[str, Any]:
    logger = setup_logging(REPO_ROOT / "update.log")
    logger.info("Starting daily VOD update (per_channel=%d)", per_channel)
    corr_path = resolve_corrections_path(db_path, corrections_path)

    existing_ids = get_existing_video_ids(db_path)
    logger.info("Existing registered video IDs in DB: %d", len(existing_ids))

    # collect_all already runs detect_non_ranked_mode in fetch_channel_metadata
    fetched = collect_all(
        sources_path=sources_path,
        thumb_dir=REPO_ROOT / "thumbnails",
        per_channel=per_channel,
        download_thumbs=False,
    )
    logger.info("Fetched %d candidate entries from %s", len(fetched), sources_path.name)

    unregistered: list[dict[str, Any]] = []
    for v in fetched:
        vid = v["video_id"]
        base_vid = v.get("base_video_id") or vid.split("#", 1)[0]
        if vid in existing_ids or base_vid in existing_ids:
            continue
        excluded, reason = detect_non_ranked_mode(v.get("title", ""), v.get("description", ""))
        if excluded:
            logger.info("Excluded unregistered video %s (%s): %s", vid, v.get("title", ""), reason)
            continue
        unregistered.append(v)

    logger.info("Unregistered ranked candidates: %d", len(unregistered))

    confirmed_new = 0
    pending_new = 0
    if unregistered:
        enriched = identify_videos(
            unregistered,
            patch_table_path=patch_table_path,
            pending_vision_path=None,
            use_ocr=False,
            player_handles_path=player_handles_path if player_handles_path.exists() else None,
            players_path=players_path,
            teams_path=teams_path,
            corrections_path=corr_path,
        )
        # Re-check mode after map identification (e.g., if map turned out to be TDM)
        final_rows: list[dict[str, Any]] = []
        for item in enriched:
            excluded, reason = detect_non_ranked_mode(
                item.get("title", ""),
                item.get("description", ""),
                map_name=item.get("map"),
            )
            if excluded:
                logger.info("Post-ID excluded %s: %s", item["video_id"], reason)
                continue
            final_rows.append(item)

        if final_rows:
            upsert_videos(db_path, final_rows, corrections_path=corr_path)
            confirmed_list = [r for r in final_rows if _is_confirmed(r)]
            unconfirmed_list = [r for r in final_rows if not _is_confirmed(r)]
            confirmed_new = len(confirmed_list)
            pending_new = len(unconfirmed_list)
            _append_pending(pending_vision_path, unconfirmed_list)
            logger.info(
                "Upserted %d new videos (confirmed=%d, pending=%d)",
                len(final_rows),
                confirmed_new,
                pending_new,
            )

    corr_res = apply_corrections_to_db(db_path, corrections_path=corr_path)
    if corr_res["applied_rows"]:
        logger.info(
            "Applied %d admin corrections from %s",
            corr_res["applied_rows"],
            corr_path.name,
        )

    payload = export_confirmed_videos(db_path, out_json_path, corrections_path=corr_path)
    logger.info("Exported %d confirmed videos to %s", payload["total"], out_json_path)

    git_res = _git_commit_and_push(
        REPO_ROOT,
        [out_json_path, out_json_path.with_suffix(".js")],
        logger=logger,
        no_push=no_push,
    )

    summary = {
        "fetched": len(fetched),
        "unregistered": len(unregistered),
        "confirmed_new": confirmed_new,
        "pending_new": pending_new,
        "published_total": payload["total"],
        "git": git_res,
    }
    logger.info("Update finished: %s", json.dumps(summary, ensure_ascii=False))
    return summary


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Daily update for Valorant Ranked VOD DB")
    parser.add_argument("--per-channel", type=int, default=5, help="Videos to check per channel")
    parser.add_argument("--no-push", action="store_true", help="Do not run git push")
    args = parser.parse_args()
    summary = run_update(per_channel=args.per_channel, no_push=args.no_push)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
