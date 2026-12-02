"""Collect YouTube video metadata and thumbnails via yt-dlp (no API key required)."""

from __future__ import annotations

import json
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import requests
import yaml


def load_sources(sources_path: Path) -> list[dict[str, Any]]:
    """Load channel definitions from sources.yaml."""
    data = yaml.safe_load(sources_path.read_text(encoding="utf-8"))
    return data.get("channels", [])


def fetch_channel_metadata(channel: dict[str, Any], limit: int = 10) -> list[dict[str, Any]]:
    """Fetch recent video metadata from a single YouTube channel using yt-dlp."""
    cmd = [
        "yt-dlp",
        "--skip-download",
        "--dump-json",
        "--ignore-errors",
        "--no-warnings",
        "--playlist-end",
        str(limit),
        channel["url"],
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    videos: list[dict[str, Any]] = []
    for line in proc.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            raw = json.loads(line)
        except json.JSONDecodeError:
            continue

        video_id = raw.get("id")
        if not video_id:
            continue

        # Normalize upload_date (YYYYMMDD -> YYYY-MM-DD)
        upload_date = raw.get("upload_date") or ""
        if len(upload_date) == 8 and upload_date.isdigit():
            published_at = f"{upload_date[:4]}-{upload_date[4:6]}-{upload_date[6:8]}"
        else:
            published_at = upload_date or "unknown"

        thumbnail_url = raw.get("thumbnail") or ""
        if not thumbnail_url and raw.get("thumbnails"):
            thumbnail_url = raw["thumbnails"][-1].get("url", "")

        videos.append(
            {
                "video_id": video_id,
                "url": raw.get("webpage_url") or f"https://www.youtube.com/watch?v={video_id}",
                "title": raw.get("title") or "",
                "description": raw.get("description") or "",
                "channel": raw.get("channel") or channel["name"],
                "channel_id": channel["id"],
                "channel_rank_tier": channel.get("rank_tier", "Immortal+"),
                "channel_fixed_player": channel.get("fixed_player"),
                "published_at": published_at,
                "thumbnail_url": thumbnail_url,
                "views": int(raw.get("view_count") or 0),
            }
        )
    return videos


def download_thumbnail(video_id: str, thumbnail_url: str, thumb_dir: Path) -> Path | None:
    """Download a video's thumbnail image locally for visual/OCR identification only."""
    if not thumbnail_url:
        return None
    thumb_dir.mkdir(parents=True, exist_ok=True)
    # Determine extension from URL or default to .jpg
    ext = ".webp" if ".webp" in thumbnail_url.lower() else ".jpg"
    out_path = thumb_dir / f"{video_id}{ext}"
    if out_path.exists() and out_path.stat().st_size > 0:
        return out_path
    try:
        resp = requests.get(thumbnail_url, timeout=15)
        resp.raise_for_status()
        out_path.write_bytes(resp.content)
        return out_path
    except Exception:
        return None


def collect_all(
    sources_path: Path,
    thumb_dir: Path,
    per_channel: int = 10,
    max_workers: int = 4,
    download_thumbs: bool = True,
) -> list[dict[str, Any]]:
    """Collect metadata from all configured channels and optionally download thumbnails."""
    channels = load_sources(sources_path)
    all_videos: list[dict[str, Any]] = []

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        future_map = {
            pool.submit(fetch_channel_metadata, ch, per_channel): ch for ch in channels
        }
        for fut in as_completed(future_map):
            try:
                all_videos.extend(fut.result())
            except Exception as exc:
                ch = future_map[fut]
                print(f"[warn] Failed channel {ch['name']}: {exc}")

    # Deduplicate by video_id
    deduped: dict[str, dict[str, Any]] = {}
    for v in all_videos:
        deduped[v["video_id"]] = v
    videos = list(deduped.values())

    if download_thumbs:
        with ThreadPoolExecutor(max_workers=8) as pool:
            thumb_futures = {
                pool.submit(download_thumbnail, v["video_id"], v["thumbnail_url"], thumb_dir): v
                for v in videos
            }
            for fut in as_completed(thumb_futures):
                v = thumb_futures[fut]
                path = fut.result()
                v["thumbnail_path"] = str(path) if path else None

    return videos
