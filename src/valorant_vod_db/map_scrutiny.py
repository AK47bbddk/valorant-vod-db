"""Resumable batch map scrutiny utilities for v2.7 (text cross-check, storyboard cache, review queue)."""

from __future__ import annotations

import json
import random
import re
import sqlite3
import time
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

from PIL import Image, ImageDraw, ImageFont

from valorant_vod_db.audit import (
    CANONICAL_MAPS,
    find_existing_storyboards,
    find_existing_thumbnail,
    save_batch_progress,
)
from valorant_vod_db.corrections import load_corrections, resolve_corrections_path
from valorant_vod_db.dictionaries import MAP_ALIASES, _alias_matches, match_dictionary, strip_accents
from valorant_vod_db.identifier import chapters_to_text
from valorant_vod_db.slow_backfill import is_rate_limit_or_antibot
from valorant_vod_db.storyboard import prepare_storyboard_frames

JST = timezone(timedelta(hours=9))

_URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)
_HASHTAG_RE = re.compile(r"(?<!\w)#[A-Za-z0-9_\u3040-\u30ff\u4e00-\u9fff]+")


def analyze_map_text_signals(row: dict[str, Any]) -> dict[str, Any]:
    """Cross-check title, chapters, and cleaned description for map signals and SEO spam."""
    title = row.get("title") or ""
    desc = row.get("description") or ""
    chapters_text = chapters_to_text(row.get("chapters_json"))

    try:
        ev = json.loads(row.get("source_evidence") or "{}")
    except json.JSONDecodeError:
        ev = {}
    map_ev = str(ev.get("map") or "")

    title_map, _ = match_dictionary(title, MAP_ALIASES)
    folded_title_map, _ = match_dictionary(strip_accents(title), MAP_ALIASES)
    chapters_map, _ = match_dictionary(chapters_text, MAP_ALIASES)

    raw_desc_maps = [
        m for m, als in MAP_ALIASES.items() if any(_alias_matches(desc, a) for a in als)
    ]
    cleaned_desc = _HASHTAG_RE.sub(" ", _URL_RE.sub(" ", desc))
    clean_desc_maps = [
        m for m, als in MAP_ALIASES.items() if any(_alias_matches(cleaned_desc, a) for a in als)
    ]

    is_desc_seo_spam = len(raw_desc_maps) >= 3
    is_desc_hashtag_only = map_ev.startswith("description_match:") and not clean_desc_maps
    title_desc_conflict = bool(
        title_map and len(clean_desc_maps) == 1 and title_map != clean_desc_maps[0]
    )

    accent_folded_title_map = (
        folded_title_map
        if (row.get("map") == "unknown" and folded_title_map is not None)
        else None
    )

    return {
        "map_evidence": map_ev,
        "title_map": title_map,
        "accent_folded_title_map": accent_folded_title_map,
        "chapters_map": chapters_map,
        "raw_desc_maps": raw_desc_maps,
        "clean_desc_maps": clean_desc_maps,
        "is_desc_seo_spam": is_desc_seo_spam,
        "is_desc_hashtag_only": is_desc_hashtag_only,
        "title_desc_conflict": title_desc_conflict,
    }


def _load_v26_review_map(v26_dir: Path) -> dict[str, dict[str, Any]]:
    disc_path = v26_dir / "final_discrepancies.json"
    fixes_path = v26_dir / "final_fixes.json"
    if not disc_path.exists():
        return {}
    discs = json.loads(disc_path.read_text(encoding="utf-8"))
    fixed_ids: set[str] = set()
    if fixes_path.exists():
        fixed_ids = {item["video_id"] for item in json.loads(fixes_path.read_text(encoding="utf-8"))}
    return {item["video_id"]: item for item in discs if item["video_id"] not in fixed_ids}


def build_map_scrutiny_targets(
    db_path: Path,
    v26_dir: Path = Path("audit_progress/v2_6_map"),
    include_resolved: bool = False,
) -> list[dict[str, Any]]:
    """Build prioritized target list from v2.6 review items, DB unknowns, and desc SEO spam."""
    v26_review = _load_v26_review_map(v26_dir)
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        db_rows = [dict(r) for r in conn.execute("SELECT * FROM videos ORDER BY published_at DESC, video_id").fetchall()]

    targets: list[dict[str, Any]] = []
    for row in db_rows:
        vid = row["video_id"]
        try:
            ev = json.loads(row.get("source_evidence") or "{}")
        except json.JSONDecodeError:
            ev = {}
        stages = ev.get("stages") or {}
        already_resolved = bool(
            ev.get("scrutiny_v2_7")
            or stages.get("map") == "admin"
            or "admin_correction:" in str(ev.get("map") or "")
        )
        if already_resolved and not include_resolved:
            continue

        sig = analyze_map_text_signals(row)
        groups: list[str] = []
        if vid in v26_review:
            groups.append("v2_6_review")
        if row["map"] == "unknown":
            groups.append("db_unknown")
        if sig["map_evidence"].startswith("description_match:") and (
            sig["is_desc_seo_spam"] or sig["is_desc_hashtag_only"]
        ):
            groups.append("desc_spam_or_hashtag")

        if not groups:
            continue

        v26_info = v26_review.get(vid, {})
        targets.append(
            {
                "video_id": vid,
                "url": row["url"],
                "title": row["title"],
                "channel": row["channel"],
                "current_map": row["map"],
                "source_groups": groups,
                "v26_blind_map": v26_info.get("blind_map"),
                "v26_confidence": v26_info.get("confidence"),
                "v26_reason": v26_info.get("reason"),
                "text_signals": sig,
                "already_resolved": already_resolved,
            }
        )

    return targets


def create_storyboard_composite(
    video_id: str,
    sb_paths: list[Path],
    thumb_path: Path | None,
    out_path: Path,
    cell_w: int = 480,
    cell_h: int = 270,
) -> Path:
    """Create a labeled composite image combining thumbnail and cached storyboard frames."""
    frames: list[tuple[str, Path]] = []
    if thumb_path is not None and thumb_path.exists():
        frames.append(("THUMB", thumb_path))
    for i, p in enumerate(sb_paths):
        frames.append((f"SB{i}", p))

    cols = 2 if len(frames) <= 4 else 3
    rows = max(1, (len(frames) + cols - 1) // cols)
    canvas = Image.new("RGB", (cols * cell_w, rows * cell_h), (18, 18, 18))
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("arial.ttf", 20)
    except Exception:
        font = ImageFont.load_default()

    for idx, (label, path) in enumerate(frames):
        r = idx // cols
        c = idx % cols
        x0 = c * cell_w
        y0 = r * cell_h
        try:
            with Image.open(path) as im:
                im_rgb = im.convert("RGB").resize((cell_w, cell_h), Image.Resampling.LANCZOS)
                canvas.paste(im_rgb, (x0, y0))
        except Exception:
            draw.rectangle([x0, y0, x0 + cell_w - 1, y0 + cell_h - 1], fill=(50, 20, 20))
        draw.rectangle([x0, y0, x0 + cell_w - 1, y0 + cell_h - 1], outline=(90, 90, 90), width=1)
        badge_text = f"{video_id} {label}" if idx == 0 else label
        bw = min(cell_w - 8, 14 * len(badge_text) + 14)
        draw.rectangle([x0 + 4, y0 + cell_h - 30, x0 + 4 + bw, y0 + cell_h - 4], fill=(0, 0, 0))
        draw.text((x0 + 10, y0 + cell_h - 27), badge_text, fill=(255, 255, 0), font=font)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, format="JPEG", quality=92)
    return out_path


def create_scrutiny_contact_sheet(
    items: list[dict[str, Any]],
    out_path: Path,
    cols: int = 2,
    cell_w: int = 640,
    cell_h: int = 360,
) -> list[dict[str, Any]]:
    """Render a high-resolution thumbnail contact sheet with cell numbers and video IDs."""
    if not items:
        return []
    rows = (len(items) + cols - 1) // cols
    canvas = Image.new("RGB", (cols * cell_w, rows * cell_h), (20, 20, 20))
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("arial.ttf", 22)
    except Exception:
        font = ImageFont.load_default()

    mapping: list[dict[str, Any]] = []
    for idx, item in enumerate(items):
        r = idx // cols
        c = idx % cols
        x0 = c * cell_w
        y0 = r * cell_h
        thumb_path = Path(item["thumb_path"])
        try:
            with Image.open(thumb_path) as im:
                im_rgb = im.convert("RGB").resize((cell_w, cell_h), Image.Resampling.LANCZOS)
                canvas.paste(im_rgb, (x0, y0))
        except Exception:
            draw.rectangle([x0, y0, x0 + cell_w - 1, y0 + cell_h - 1], fill=(50, 20, 20))

        draw.rectangle([x0, y0, x0 + cell_w - 1, y0 + cell_h - 1], outline=(80, 80, 80), width=1)
        label = f"#{idx:02d} {item['video_id']}"
        bw = min(cell_w - 8, 13 * len(label) + 16)
        draw.rectangle([x0 + 4, y0 + cell_h - 32, x0 + 4 + bw, y0 + cell_h - 4], fill=(0, 0, 0))
        draw.text((x0 + 10, y0 + cell_h - 30), label, fill=(255, 255, 0), font=font)
        mapping.append({"cell_idx": idx, "video_id": item["video_id"]})

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, format="JPEG", quality=92)
    return mapping


def _is_storyboard_antibot_status(status: str) -> bool:
    low = (status or "").lower()
    if is_rate_limit_or_antibot(low):
        return True
    return "yt_dlp_no_metadata" in low


def fetch_storyboard_safely_serial(
    video_ids: list[str],
    storyboards_dir: Path,
    sleep_range: tuple[float, float] = (5.0, 10.0),
    fetcher: Callable[[str, Path], tuple[list[str], str]] | None = None,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> dict[str, Any]:
    """Fetch missing storyboards strictly serially and slowly; abort immediately on anti-bot signals."""
    fn = fetcher or (lambda vid, out_dir: prepare_storyboard_frames(vid, out_dir, num_frames=4))
    fetched: dict[str, list[str]] = {}
    failed: dict[str, str] = {}
    aborted = False
    abort_reason = ""

    for idx, vid in enumerate(video_ids):
        if idx > 0 and sleep_range[1] > 0:
            delay = random.uniform(*sleep_range)
            if delay > 0:
                sleep_fn(delay)

        frames, status = fn(vid, storyboards_dir)
        if frames:
            fetched[vid] = frames
            continue

        failed[vid] = status
        if _is_storyboard_antibot_status(status):
            aborted = True
            abort_reason = status
            break

    return {
        "fetched": fetched,
        "failed": failed,
        "aborted_on_antibot": aborted,
        "abort_reason": abort_reason,
    }


def _classify_target_tier(
    target: dict[str, Any],
    sb_paths: list[Path],
    thumb_path: Path | None,
) -> str:
    sig = target["text_signals"]
    if sig.get("accent_folded_title_map"):
        return "tier1_text_confirmed"
    if sb_paths:
        return "tier2_storyboard_cached"
    if sig.get("is_desc_seo_spam") or sig.get("is_desc_hashtag_only"):
        return "tier3_desc_spam_or_hashtag"
    v26_reason = (target.get("v26_reason") or "").lower()
    if target.get("v26_confidence") == "none" or "banner" in v26_reason:
        return "tier5_banner_or_unverifiable"
    if thumb_path is None and target["current_map"] == "unknown":
        return "tier4_vision_needed"
    return "tier4_vision_needed"


def run_map_scrutiny_batches(
    db_path: Path,
    v26_dir: Path = Path("audit_progress/v2_6_map"),
    out_dir: Path = Path("audit_progress/v2_7_map_scrutiny"),
    thumbs_dir: Path = Path("thumbnails"),
    storyboards_dir: Path = Path("storyboards"),
    batch_size: int = 50,
    resume: bool = True,
    fetch_missing_storyboards: bool = False,
    sb_fetcher: Callable[[str, Path], tuple[list[str], str]] | None = None,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> dict[str, Any]:
    """Run resumable batch map scrutiny, caching composites and writing prioritized review lists."""
    out_dir.mkdir(parents=True, exist_ok=True)
    targets = build_map_scrutiny_targets(db_path, v26_dir=v26_dir)

    existing_by_vid: dict[str, dict[str, Any]] = {}
    if resume:
        for bp in sorted(out_dir.glob("batch_*.json")):
            try:
                for rec in json.loads(bp.read_text(encoding="utf-8")):
                    existing_by_vid[rec["video_id"]] = rec
            except Exception:
                continue

    sheets_dir = out_dir / "sb_sheets"
    processed: list[dict[str, Any]] = []
    antibot_aborted = False
    antibot_reason = ""
    reused_count = 0
    newly_processed_count = 0

    for t in targets:
        vid = t["video_id"]
        prev = existing_by_vid.get(vid)
        if (
            resume
            and prev is not None
            and prev.get("current_map") == t["current_map"]
            and prev.get("source_groups") == t["source_groups"]
        ):
            # Refresh composite path check in case local cache was added
            sb_paths = find_existing_storyboards(vid, storyboards_dir)
            if sb_paths and not prev.get("sb_composite_path"):
                comp = create_storyboard_composite(
                    vid, sb_paths, find_existing_thumbnail(vid, thumbs_dir), sheets_dir / f"{vid}_composite.jpg"
                )
                prev["sb_composite_path"] = str(comp)
                prev["sb_count"] = len(sb_paths)
                prev["tier"] = _classify_target_tier(t, sb_paths, find_existing_thumbnail(vid, thumbs_dir))
            processed.append(prev)
            reused_count += 1
            continue

        thumb_path = find_existing_thumbnail(vid, thumbs_dir)
        sb_paths = find_existing_storyboards(vid, storyboards_dir)

        if not sb_paths and fetch_missing_storyboards and not antibot_aborted:
            fetch_res = fetch_storyboard_safely_serial(
                [vid],
                storyboards_dir,
                fetcher=sb_fetcher,
                sleep_fn=sleep_fn,
            )
            if fetch_res["aborted_on_antibot"]:
                antibot_aborted = True
                antibot_reason = fetch_res["abort_reason"]
            sb_paths = find_existing_storyboards(vid, storyboards_dir)

        comp_path: str | None = None
        if sb_paths:
            comp = create_storyboard_composite(
                vid, sb_paths, thumb_path, sheets_dir / f"{vid}_composite.jpg"
            )
            comp_path = str(comp)

        tier = _classify_target_tier(t, sb_paths, thumb_path)
        rec = {
            **t,
            "tier": tier,
            "thumb_path": str(thumb_path) if thumb_path else None,
            "sb_count": len(sb_paths),
            "sb_paths": [str(p) for p in sb_paths],
            "sb_composite_path": comp_path,
            "suggested_map": t["text_signals"].get("accent_folded_title_map") or t.get("v26_blind_map"),
        }
        processed.append(rec)
        newly_processed_count += 1

    # Save atomically in batch_*.json
    old_batches = sorted(out_dir.glob("batch_*.json"))
    num_batches = (len(processed) + batch_size - 1) // batch_size if processed else 0
    for b_idx in range(num_batches):
        chunk = processed[b_idx * batch_size : (b_idx + 1) * batch_size]
        save_batch_progress(out_dir / f"batch_{b_idx:02d}.json", chunk)
    for extra_bp in old_batches[num_batches:]:
        extra_bp.unlink(missing_ok=True)

    tier_counts = dict(Counter(r["tier"] for r in processed))
    group_counts = dict(Counter(g for r in processed for g in r["source_groups"]))

    review_json_path = out_dir / "review_list.json"
    review_json_path.write_text(
        json.dumps(processed, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    md_lines = [
        "# v2.7 マップ精査 対象リスト",
        "",
        f"- 生成日時: {datetime.now(JST).isoformat(timespec='seconds')}",
        f"- 対象総数: **{len(processed)}件**",
        f"- 優先度内訳: `{json.dumps(tier_counts, ensure_ascii=False)}`",
        "",
        "## 優先度別サマリ（管理者修正 `corrections.yaml` 用ひな形付き）",
        "",
    ]
    tier_order = [
        "tier1_text_confirmed",
        "tier2_storyboard_cached",
        "tier3_desc_spam_or_hashtag",
        "tier4_vision_needed",
        "tier5_banner_or_unverifiable",
    ]
    for tier_name in tier_order:
        items = [r for r in processed if r["tier"] == tier_name]
        if not items:
            continue
        md_lines.append(f"### {tier_name} ({len(items)}件)")
        md_lines.append("")
        md_lines.append("| video_id | 現在map | 候補map | 根拠/メモ | corrections.yaml 例 |")
        md_lines.append("|---|---|---|---|---|")
        for r in items[:60]:
            cand = r.get("suggested_map") or "?"
            reason = r.get("v26_reason") or r["text_signals"].get("map_evidence") or ""
            hint = f"`{r['video_id']}: {{ map: {cand} }}`" if cand in CANONICAL_MAPS else f"`{r['video_id']}: {{ map: <Map> }}`"
            md_lines.append(
                f"| [{r['video_id']}]({r['url']}) | {r['current_map']} | {cand} | {reason[:60]} | {hint} |"
            )
        if len(items) > 60:
            md_lines.append(f"| ... | ({len(items) - 60}件省略; `review_list.json` 参照) | | | |")
        md_lines.append("")

    (out_dir / "review_list.md").write_text("\n".join(md_lines), encoding="utf-8")

    state = {
        "updated_at": datetime.now(JST).isoformat(timespec="seconds"),
        "total_targets": len(processed),
        "batches_count": num_batches,
        "batch_size": batch_size,
        "reused_count": reused_count,
        "newly_processed_count": newly_processed_count,
        "tier_counts": tier_counts,
        "group_counts": group_counts,
        "antibot_aborted": antibot_aborted,
        "antibot_reason": antibot_reason,
    }
    state_tmp = out_dir / "state.tmp"
    state_tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    state_tmp.replace(out_dir / "state.json")
    return state


def apply_map_scrutiny_fixes(
    db_path: Path,
    fixes: list[dict[str, Any]],
    corrections_path: Path | None = None,
) -> int:
    """Apply high-confidence v2.7 map scrutiny fixes to vod.db, respecting admin corrections."""
    if not fixes or not db_path.exists():
        return 0

    now_iso = datetime.now(JST).isoformat(timespec="seconds")
    corrections = load_corrections(resolve_corrections_path(db_path, corrections_path))
    updated = 0

    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        for fix in fixes:
            vid = fix["video_id"]
            if "map" in corrections.get(vid, {}).get("fields", {}):
                continue
            new_map = fix["new_map"]
            if new_map not in CANONICAL_MAPS:
                raise ValueError(f"Invalid map '{new_map}' in scrutiny fix for '{vid}'.")

            row = conn.execute(
                "SELECT map, confidence_json, source_evidence FROM videos WHERE video_id = ?",
                (vid,),
            ).fetchone()
            if row is None:
                continue

            old_map = row["map"]
            try:
                conf = json.loads(row["confidence_json"] or "{}")
            except json.JSONDecodeError:
                conf = {}
            try:
                ev = json.loads(row["source_evidence"] or "{}")
            except json.JSONDecodeError:
                ev = {}

            if (ev.get("stages") or {}).get("map") == "admin" or "admin_correction:" in str(
                ev.get("map") or ""
            ):
                continue

            method = fix.get("method", "scrutiny")
            conf["map"] = "high"
            ev.setdefault("map_before_v2_7_scrutiny", ev.get("map"))
            ev["map"] = f"scrutiny_v2_7:{method}:{old_map}->{new_map}"
            stages = ev.setdefault("stages", {})
            if isinstance(stages, dict):
                stages["map"] = "stage3" if "storyboard" in method else (
                    "baseline" if "text" in method else "stage2"
                )
            if isinstance(ev.get("conflicts"), dict):
                ev["conflicts"].pop("map", None)
                if not ev["conflicts"]:
                    ev.pop("conflicts", None)
            ev["scrutiny_v2_7"] = {
                "old_map": old_map,
                "new_map": new_map,
                "method": method,
                "reason": fix["reason"],
                "scrutinized_at": now_iso,
            }

            conn.execute(
                "UPDATE videos SET map = ?, confidence_json = ?, source_evidence = ? WHERE video_id = ?",
                (
                    new_map,
                    json.dumps(conf, ensure_ascii=False),
                    json.dumps(ev, ensure_ascii=False),
                    vid,
                ),
            )
            updated += 1
        conn.commit()
    return updated
