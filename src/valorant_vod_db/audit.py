"""Blind Vision audit utilities for v2.3 agent misidentification investigation."""

from __future__ import annotations

import json
import sqlite3
import time
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import requests
from PIL import Image, ImageDraw, ImageFont

from valorant_vod_db.corrections import load_corrections, resolve_corrections_path

JST = timezone(timedelta(hours=9))

THUMB_EXTENSIONS = ("jpg", "jpeg", "webp", "png")

# Known canonical agent names in Valorant VOD DB
CANONICAL_AGENTS = [
    "Astra", "Breach", "Brimstone", "Chamber", "Clove", "Cypher", "Deadlock",
    "Fade", "Gekko", "Harbor", "Hush", "Iso", "Jett", "KAY/O", "Killjoy",
    "Miks", "Neon", "Omen", "Phoenix", "Raze", "Reyna", "Sage", "Skye",
    "Sova", "Tejo", "Veto", "Viper", "Vyse", "Waylay", "Yoru",
]


def base_video_id(video_id: str) -> str:
    """Extract the underlying YouTube video ID from a possibly split video_id."""
    return video_id.split("#", 1)[0].split("__", 1)[0]


def find_existing_thumbnail(video_id: str, thumbs_dir: Path) -> Path | None:
    """Return path to an existing thumbnail file for video_id or its base ID."""
    for vid in (video_id, base_video_id(video_id)):
        for ext in THUMB_EXTENSIONS:
            p = thumbs_dir / f"{vid}.{ext}"
            if p.exists() and p.stat().st_size > 0:
                return p
    return None


def download_missing_thumbnails(
    videos: list[dict[str, Any]],
    thumbs_dir: Path,
    sleep_sec: float = 0.05,
    max_consecutive_errors: int = 5,
    session: requests.Session | None = None,
) -> dict[str, Any]:
    """Download missing thumbnails from thumbnail_url (CDN) with abnormal-response guard.

    Stops early if `max_consecutive_errors` consecutive abnormal responses occur.
    """
    thumbs_dir.mkdir(parents=True, exist_ok=True)
    sess = session or requests.Session()
    downloaded = 0
    already_present = 0
    failed: list[dict[str, str]] = []
    consecutive_errors = 0
    aborted = False

    for v in videos:
        vid = v["video_id"]
        if find_existing_thumbnail(vid, thumbs_dir) is not None:
            already_present += 1
            continue

        url = v.get("thumbnail_url") or ""
        if not url:
            failed.append({"video_id": vid, "reason": "empty_thumbnail_url"})
            continue

        bvid = base_video_id(vid)
        out_path = thumbs_dir / f"{bvid}.jpg"
        try:
            resp = sess.get(url, timeout=15)
            if resp.status_code == 200 and resp.content:
                out_path.write_bytes(resp.content)
                downloaded += 1
                consecutive_errors = 0
            else:
                consecutive_errors += 1
                failed.append({"video_id": vid, "reason": f"http_{resp.status_code}"})
        except Exception as exc:
            consecutive_errors += 1
            failed.append({"video_id": vid, "reason": f"exc:{exc}"})

        if consecutive_errors >= max_consecutive_errors:
            aborted = True
            break

        if sleep_sec > 0:
            time.sleep(sleep_sec)

    return {
        "already_present": already_present,
        "downloaded": downloaded,
        "failed_count": len(failed),
        "failed": failed,
        "aborted_on_errors": aborted,
    }


def create_contact_sheet(
    items: list[dict[str, Any]],
    out_path: Path,
    cols: int = 4,
    cell_w: int = 480,
    cell_h: int = 270,
) -> list[dict[str, Any]]:
    """Render a blind contact sheet with ONLY numeric cell indices (#00, #01, ...).

    `items` must be dicts with `video_id` and `thumb_path` (Path).
    Returns mapping list of {cell_idx, label, video_id} without exposing current labels.
    """
    if not items:
        return []

    rows = (len(items) + cols - 1) // cols
    canvas = Image.new("RGB", (cols * cell_w, rows * cell_h), (20, 20, 20))
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("arial.ttf", 24)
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

        # Subtle border & index badge in bottom-left (away from top-left / top-center HUD)
        draw.rectangle([x0, y0, x0 + cell_w - 1, y0 + cell_h - 1], outline=(80, 80, 80), width=1)
        label = f"#{idx:02d}"
        badge_w, badge_h = 62, 30
        bx0, by0 = x0 + 4, y0 + cell_h - badge_h - 4
        draw.rectangle([bx0, by0, bx0 + badge_w, by0 + badge_h], fill=(0, 0, 0))
        draw.text((bx0 + 6, by0 + 2), label, fill=(255, 255, 0), font=font)

        mapping.append({
            "cell_idx": idx,
            "label": label,
            "video_id": item["video_id"],
        })

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, format="JPEG", quality=92)
    return mapping


CANONICAL_MAPS = [
    "Ascent", "Bind", "Haven", "Split", "Icebox", "Breeze", "Fracture",
    "Pearl", "Lotus", "Sunset", "Abyss", "Corrode", "Summit",
]


def find_existing_storyboards(video_id: str, storyboards_dir: Path) -> list[Path]:
    """Return sorted paths to existing storyboard sheets for video_id or its base ID."""
    if not storyboards_dir.exists():
        return []
    bvid = base_video_id(video_id)
    found: list[Path] = []
    for vid in dict.fromkeys((video_id, bvid)):
        matches = sorted(p for p in storyboards_dir.glob(f"{vid}_sb*.jpg") if p.is_file() and p.stat().st_size > 0)
        if matches:
            found.extend(matches)
            break
    return found


def classify_root_cause(source_evidence_str: str | None, field: str = "agent") -> dict[str, str]:
    """Classify which pipeline stage assigned the field label and what matched."""
    try:
        ev = json.loads(source_evidence_str or "{}")
    except json.JSONDecodeError:
        return {"stage": "unknown", "raw_evidence": str(source_evidence_str or ""), "match_detail": "invalid_json"}

    field_ev = str(ev.get(field) or "")
    if not field_ev or ("no_match" in field_ev and "vision:" not in field_ev and not field_ev.endswith("; vision")):
        return {"stage": "unidentified", "raw_evidence": field_ev, "match_detail": field_ev or "empty"}

    lower = field_ev.lower()
    if lower.startswith("stage3:") or "storyboard" in lower:
        return {"stage": "storyboard", "raw_evidence": field_ev, "match_detail": field_ev}

    if (
        lower.startswith("stage2:")
        or lower.startswith("vision_thumb")
        or "vision:stage2" in lower
        or "; vision:" in lower
        or lower.endswith("; vision")
    ):
        return {"stage": "thumbnail_vision", "raw_evidence": field_ev, "match_detail": field_ev}

    if lower.startswith("title_match:"):
        return {"stage": "text", "raw_evidence": field_ev, "match_detail": f"title_match ({field_ev.split(':', 1)[1]})"}
    if lower.startswith("description_match:"):
        return {"stage": "text", "raw_evidence": field_ev, "match_detail": f"description_match ({field_ev.split(':', 1)[1]})"}
    if lower.startswith("thumbnail_ocr:"):
        return {"stage": "text", "raw_evidence": field_ev, "match_detail": f"thumbnail_ocr ({field_ev.split(':', 1)[1]})"}
    if lower.startswith("stage1:"):
        return {"stage": "text", "raw_evidence": field_ev, "match_detail": field_ev}

    return {"stage": "other", "raw_evidence": field_ev, "match_detail": field_ev}


def build_confusion_matrix(
    records: list[dict[str, Any]],
    current_key: str = "current_agent",
    blind_key: str = "blind_agent",
) -> dict[str, dict[str, int]]:
    """Build confusion matrix[current_label][blind_label] = count."""
    matrix: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for rec in records:
        cur = rec.get(current_key) or "unknown"
        blind = rec.get(blind_key) or "unknown"
        matrix[cur][blind] += 1
    return {k: dict(sorted(v.items(), key=lambda x: (-x[1], x[0]))) for k, v in sorted(matrix.items())}


def save_batch_progress(batch_path: Path, records: list[dict[str, Any]]) -> None:
    """Persist a single audit batch progress file atomically."""
    batch_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = batch_path.with_suffix(".tmp")
    tmp_path.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp_path.replace(batch_path)


def load_all_progress(progress_dir: Path) -> dict[str, dict[str, Any]]:
    """Load all batch_*.json progress files keyed by video_id."""
    by_vid: dict[str, dict[str, Any]] = {}
    if not progress_dir.exists():
        return by_vid
    for p in sorted(progress_dir.glob("batch_*.json")):
        data = json.loads(p.read_text(encoding="utf-8"))
        for rec in data:
            by_vid[rec["video_id"]] = rec
    return by_vid


def apply_audit_fixes(db_path: Path, fixes: list[dict[str, Any]]) -> int:
    """Apply high-confidence agent corrections to vod.db and record audit evidence.

    Each item in `fixes` must have: `video_id`, `new_agent`, `reason`, `image_type`.
    Only updates `agent`, `confidence_json['agent']`, and `source_evidence`.
    """
    if not fixes:
        return 0

    now_iso = datetime.now(JST).isoformat(timespec="seconds")
    corrections = load_corrections(resolve_corrections_path(db_path))
    updated = 0
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        for fix in fixes:
            vid = fix["video_id"]
            if "agent" in corrections.get(vid, {}).get("fields", {}):
                continue
            row = conn.execute(
                "SELECT agent, confidence_json, source_evidence FROM videos WHERE video_id = ?",
                (vid,),
            ).fetchone()
            if row is None:
                continue

            old_agent = row["agent"]
            try:
                conf = json.loads(row["confidence_json"] or "{}")
            except json.JSONDecodeError:
                conf = {}
            try:
                ev = json.loads(row["source_evidence"] or "{}")
            except json.JSONDecodeError:
                ev = {}
            if (ev.get("stages") or {}).get("agent") == "admin" or "admin_correction:" in str(ev.get("agent") or ""):
                continue

            conf["agent"] = "high"
            ev["agent_before_v2_3_audit"] = ev.get("agent")
            ev["agent"] = f"audit_v2_3:{fix['image_type']}:{old_agent}->{fix['new_agent']}"
            ev["audit_v2_3"] = {
                "old_agent": old_agent,
                "new_agent": fix["new_agent"],
                "reason": fix["reason"],
                "image_type": fix["image_type"],
                "audited_at": now_iso,
            }

            conn.execute(
                "UPDATE videos SET agent = ?, confidence_json = ?, source_evidence = ? WHERE video_id = ?",
                (
                    fix["new_agent"],
                    json.dumps(conf, ensure_ascii=False),
                    json.dumps(ev, ensure_ascii=False),
                    vid,
                ),
            )
            updated += 1
        conn.commit()
    return updated


def apply_map_audit_fixes(db_path: Path, fixes: list[dict[str, Any]]) -> int:
    """Apply high-confidence map corrections to vod.db and record v2.6 audit evidence.

    Each item in `fixes` must have: `video_id`, `new_map`, `reason`, `image_type`.
    Only updates `map`, `confidence_json['map']`, and `source_evidence`.
    """
    if not fixes:
        return 0

    now_iso = datetime.now(JST).isoformat(timespec="seconds")
    corrections = load_corrections(resolve_corrections_path(db_path))
    updated = 0
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        for fix in fixes:
            vid = fix["video_id"]
            if "map" in corrections.get(vid, {}).get("fields", {}):
                continue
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
            if (ev.get("stages") or {}).get("map") == "admin" or "admin_correction:" in str(ev.get("map") or ""):
                continue

            conf["map"] = "high"
            ev["map_before_v2_6_audit"] = ev.get("map")
            ev["map"] = f"audit_v2_6:{fix['image_type']}:{old_map}->{fix['new_map']}"
            ev["audit_v2_6"] = {
                "old_map": old_map,
                "new_map": fix["new_map"],
                "reason": fix["reason"],
                "image_type": fix["image_type"],
                "audited_at": now_iso,
            }

            conn.execute(
                "UPDATE videos SET map = ?, confidence_json = ?, source_evidence = ? WHERE video_id = ?",
                (
                    fix["new_map"],
                    json.dumps(conf, ensure_ascii=False),
                    json.dumps(ev, ensure_ascii=False),
                    vid,
                ),
            )
            updated += 1
        conn.commit()
    return updated
