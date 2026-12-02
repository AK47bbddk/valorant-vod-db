"""Storyboard sprite-sheet fetching and frame slicing for Stage 3 identification."""

from __future__ import annotations

import json
import subprocess
from io import BytesIO
from pathlib import Path
from typing import Any

import requests
from PIL import Image


def select_best_storyboard(formats: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Select the highest-resolution YouTube storyboard format with image fragments."""
    candidates: list[dict[str, Any]] = []
    for fmt in formats or []:
        if not isinstance(fmt, dict):
            continue
        is_sb = fmt.get("vcodec") == "images" or "storyboard" in str(
            fmt.get("format_note", "")
        ).lower()
        frags = fmt.get("fragments") or []
        if is_sb and frags:
            candidates.append(fmt)

    if not candidates:
        return None

    return max(
        candidates,
        key=lambda f: (int(f.get("width") or 0) * int(f.get("height") or 0), len(f.get("fragments") or [])),
    )


def fetch_storyboard_metadata(video_id: str) -> tuple[dict[str, Any] | None, str]:
    """Fetch storyboard format metadata for a single YouTube video via yt-dlp (--skip-download)."""
    url = f"https://www.youtube.com/watch?v={video_id}"
    cmd = [
        "yt-dlp",
        "--skip-download",
        "--dump-json",
        "--ignore-errors",
        "--no-warnings",
        url,
    ]
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
        )
    except Exception as exc:
        return None, f"yt_dlp_error:{exc}"

    for line in proc.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            data = json.loads(line)
        except json.JSONDecodeError:
            continue
        sb = select_best_storyboard(data.get("formats") or [])
        if sb:
            return sb, "ok"
        return None, "no_storyboard_format_in_yt_dlp"

    return None, "yt_dlp_no_metadata"


def _pick_fragment_indices(total: int, num_frames: int) -> list[int]:
    """Pick evenly spaced fragment indices, avoiding intro/outro edges when possible."""
    if total <= 0 or num_frames <= 0:
        return []
    if total <= num_frames:
        return list(range(total))
    # Skip first and last fragment if enough fragments exist
    start = 1 if total >= num_frames + 2 else 0
    end = total - 2 if total >= num_frames + 2 else total - 1
    if num_frames == 1:
        return [(start + end) // 2]
    step = (end - start) / (num_frames - 1)
    indices = [round(start + i * step) for i in range(num_frames)]
    # Deduplicate while preserving order
    seen: set[int] = set()
    unique: list[int] = []
    for idx in indices:
        if idx not in seen:
            seen.add(idx)
            unique.append(idx)
    return unique


def slice_storyboard_frames(
    video_id: str,
    sb_format: dict[str, Any],
    out_dir: Path,
    num_frames: int = 4,
) -> tuple[list[str], str]:
    """Download selected storyboard sprite sheets and slice representative frames.

    Returns (saved_frame_paths, status_message). Never downloads video streams.
    """
    fragments = sb_format.get("fragments") or []
    if not fragments:
        return [], "storyboard_unavailable:empty_fragments"

    rows = max(1, int(sb_format.get("rows") or 1))
    cols = max(1, int(sb_format.get("columns") or 1))
    indices = _pick_fragment_indices(len(fragments), num_frames)

    out_dir.mkdir(parents=True, exist_ok=True)
    saved_paths: list[str] = []

    for out_idx, frag_idx in enumerate(indices):
        out_path = out_dir / f"{video_id}_sb{out_idx}.jpg"
        if out_path.exists() and out_path.stat().st_size > 0:
            saved_paths.append(str(out_path))
            continue

        frag = fragments[frag_idx]
        frag_url = frag.get("url") if isinstance(frag, dict) else None
        if not frag_url:
            continue

        try:
            resp = requests.get(frag_url, timeout=15)
            resp.raise_for_status()
            img = Image.open(BytesIO(resp.content)).convert("RGB")
        except Exception:
            continue

        tile_w = img.width // cols
        tile_h = img.height // rows
        if tile_w <= 0 or tile_h <= 0:
            continue

        # Pick center tile from the sprite sheet
        r = rows // 2
        c = cols // 2
        box = (c * tile_w, r * tile_h, (c + 1) * tile_w, (r + 1) * tile_h)
        tile = img.crop(box)
        tile.save(out_path, format="JPEG", quality=90)
        saved_paths.append(str(out_path))

    if not saved_paths:
        return [], "storyboard_unavailable:download_or_slice_failed"
    return saved_paths, "ok"


def prepare_storyboard_frames(
    video_id: str,
    out_dir: Path,
    cached_storyboards: list[dict[str, Any]] | None = None,
    num_frames: int = 4,
) -> tuple[list[str], str]:
    """Ensure storyboard frames exist for video_id, using cache or fetching metadata."""
    base_id = video_id.split("#")[0]
    existing = sorted(out_dir.glob(f"{base_id}_sb*.jpg")) if out_dir.exists() else []
    if existing and all(p.stat().st_size > 0 for p in existing):
        return [str(p) for p in existing], "ok_cached"

    sb_format = select_best_storyboard(cached_storyboards or [])
    if sb_format is None and cached_storyboards is None:
        sb_format, status = fetch_storyboard_metadata(base_id)
        if sb_format is None:
            return [], f"storyboard_unavailable:{status}"
    elif sb_format is None:
        return [], "storyboard_unavailable:no_storyboard_format"

    return slice_storyboard_frames(base_id, sb_format, out_dir, num_frames=num_frames)
