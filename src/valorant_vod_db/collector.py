"""Collect YouTube video metadata and thumbnails via yt-dlp (no API key required)."""

from __future__ import annotations

import json
import logging
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import requests
import yaml

from valorant_vod_db.dictionaries import AGENT_ALIASES, MAP_ALIASES, match_dictionary

logger = logging.getLogger(__name__)

_TDM_MAPS = {"Drift", "Kasbah", "Piazza", "District", "Glitch"}
_TITLE_MODE_EXCLUDE_RE = re.compile(
    r"(?:\b(?:death\s*match|team\s*death\s*match|tdm|dm)\b|チームデスマッチ|デスマッチ|チーデス)",
    re.IGNORECASE,
)
_DESC_MODE_EXCLUDE_RE = re.compile(
    r"(?:\b(?:death\s*match|team\s*death\s*match|tdm)\b|チームデスマッチ|デスマッチ|チーデス)",
    re.IGNORECASE,
)
_TITLE_TDM_MAP_STRONG_RE = re.compile(r"\b(drift|kasbah|piazza)\b", re.IGNORECASE)
_STICK_DRIFT_RE = re.compile(r"\bstick\s+drift\b", re.IGNORECASE)
_TITLE_TDM_MAP_CONTEXT_RE = re.compile(
    r"\b(district|glitch)\b.*\b(tdm|death\s*match|warmup|mode|map)\b|"
    r"\b(tdm|death\s*match|warmup|mode|map)\b.*\b(district|glitch)\b",
    re.IGNORECASE,
)
_VALORANT_SIGNAL_RE = re.compile(
    r"(?:\b(?:valorant|vct|radiant|immortal|ascendant|playvalorant)\b|ヴァロラント|tracker\.gg/valorant)",
    re.IGNORECASE,
)
_NON_VALORANT_GAME_RE = re.compile(
    r"(?:\b(?:gta\s*(?:6|vi|5|v|online)|grand\s+theft\s+auto|fortnite|apex\s+legends|overwatch(?:\s*2)?|"
    r"counter-strike|cs2|cs:?go|league\s+of\s+legends|teamfight\s+tactics|minecraft|"
    r"call\s+of\s+duty|warzone|marvel\s+rivals|escape\s+from\s+tarkov|pubg|rainbow\s+six|r6\s+siege|"
    r"rocket\s+league|elden\s+ring|battlefield)\b|フォートナイト|エーペックス|オーバーウォッチ|マインクラフト|マイクラ)",
    re.IGNORECASE,
)


def detect_non_valorant_game(title: str, description: str = "") -> tuple[bool, str]:
    """Conservatively detect non-Valorant game videos when no Valorant signal is present."""
    t = title or ""
    d = description or ""
    m = _NON_VALORANT_GAME_RE.search(t)
    if not m:
        return False, ""
    if _VALORANT_SIGNAL_RE.search(f"{t}\n{d}"):
        return False, ""
    return True, f"non_valorant_game:{m.group(0)}"


def detect_non_ranked_mode(
    title: str,
    description: str = "",
    map_name: str | None = None,
) -> tuple[bool, str]:
    """Detect whether a video is DM/TDM or non-Valorant (non-ranked) and return (excluded, reason)."""
    non_val, non_val_reason = detect_non_valorant_game(title, description)
    if non_val:
        return True, non_val_reason
    if map_name and map_name.strip().title() in _TDM_MAPS:
        return True, f"tdm_map:{map_name.strip().title()}"

    t = title or ""
    d = description or ""

    m_title = _TITLE_MODE_EXCLUDE_RE.search(t)
    if m_title:
        return True, f"title_keyword:{m_title.group(0)}"

    m_map = _TITLE_TDM_MAP_STRONG_RE.search(t)
    if m_map and not _STICK_DRIFT_RE.search(t):
        return True, f"title_tdm_map:{m_map.group(0)}"

    m_ctx = _TITLE_TDM_MAP_CONTEXT_RE.search(t)
    if m_ctx:
        return True, f"title_tdm_map_context:{m_ctx.group(0)}"

    m_desc = _DESC_MODE_EXCLUDE_RE.search(d)
    if m_desc:
        return True, f"description_keyword:{m_desc.group(0)}"

    return False, ""


_NON_MATCH_CHAPTER_RE = re.compile(
    r"^(intro|outro|buy\s*phase|round\s*\d+|pistol(\s*round)?|bonus(\s*round)?|"
    r"half(\s*time)?|overtime|ot|highlight|clutch|ace|ending|subscribe)\b",
    re.IGNORECASE,
)
_EXPLICIT_MATCH_RE = re.compile(
    r"(\b(game|match|map|vod)\s*#?\d+\b|\d+試合目)",
    re.IGNORECASE,
)
_MULTI_MATCH_TITLE_RE = re.compile(
    r"(\b([2-9]|1\d)\s*(games?|matches?|maps?)\b|\bfull\s*(stream|vod)\b|"
    r"\bback\s*to\s*back\b|複数試合)",
    re.IGNORECASE,
)
_DESC_TS_LINE_RE = re.compile(
    r"^\s*(?:[-*•]\s*)?((?:\d{1,2}:)?\d{1,2}:\d{2})\s*[-–—:|]?\s*(.+?)\s*$"
)


def _parse_timestamp_sec(ts: str) -> int:
    """Convert MM:SS or HH:MM:SS timestamp string to total seconds."""
    parts = [int(p) for p in ts.split(":")]
    if len(parts) == 2:
        return parts[0] * 60 + parts[1]
    if len(parts) == 3:
        return parts[0] * 3600 + parts[1] * 60 + parts[2]
    return 0


def _is_match_boundary_label(label: str) -> tuple[bool, bool]:
    """Return (is_candidate, has_explicit_match_or_entity_cue) for a segment label."""
    cleaned = label.strip()
    if not cleaned or _NON_MATCH_CHAPTER_RE.match(cleaned):
        return False, False
    has_explicit = bool(_EXPLICIT_MATCH_RE.search(cleaned))
    has_map = match_dictionary(cleaned, MAP_ALIASES)[0] is not None
    has_agent = match_dictionary(cleaned, AGENT_ALIASES)[0] is not None
    return True, (has_explicit or has_map or has_agent)


def _select_match_segments(
    candidates: list[tuple[int, str]],
    duration: float | None,
) -> list[tuple[int, str]]:
    """Filter candidate (start_sec, label) pairs to valid multi-match boundaries."""
    filtered: list[tuple[int, str, bool]] = []
    for start_sec, label in sorted(candidates, key=lambda x: x[0]):
        is_cand, has_cue = _is_match_boundary_label(label)
        if not is_cand:
            continue
        if filtered and (start_sec - filtered[-1][0]) < 300:
            continue
        filtered.append((start_sec, label.strip(), has_cue))

    if len(filtered) < 2:
        return []

    explicit_count = sum(1 for _, _, cue in filtered if cue)
    if explicit_count >= 2:
        return [(s, lbl) for s, lbl, _ in filtered]

    # Without explicit game/map/agent cues, require long video (>=45m) and >=10m spacing
    if (duration or 0) >= 2700:
        spaced = [filtered[0]]
        for item in filtered[1:]:
            if (item[0] - spaced[-1][0]) >= 600:
                spaced.append(item)
        if len(spaced) >= 2:
            return [(s, lbl) for s, lbl, _ in spaced]

    return []


def split_multi_match_video(video: dict[str, Any]) -> list[dict[str, Any]]:
    """Split a multi-match video into 1-match entries when chapter/timestamp evidence exists."""
    base_id = video["video_id"]
    base_url = f"https://www.youtube.com/watch?v={base_id}"
    duration = video.get("duration")
    chapters = video.get("chapters") or []
    description = video.get("description") or ""
    title = video.get("title") or ""

    segments: list[tuple[int, str]] = []
    evidence_source = ""

    if chapters:
        ch_cands = [
            (int(ch.get("start_time") or 0), str(ch.get("title") or ""))
            for ch in chapters
            if isinstance(ch, dict)
        ]
        segments = _select_match_segments(ch_cands, duration)
        if segments:
            evidence_source = "chapters"

    if not segments and description:
        desc_cands: list[tuple[int, str]] = []
        for line in description.splitlines():
            m = _DESC_TS_LINE_RE.match(line)
            if m:
                desc_cands.append((_parse_timestamp_sec(m.group(1)), m.group(2)))
        segments = _select_match_segments(desc_cands, duration)
        if segments:
            evidence_source = "description_timestamps"

    if len(segments) >= 2:
        entries: list[dict[str, Any]] = []
        for idx, (start_sec, label) in enumerate(segments, start=1):
            entry = dict(video)
            entry["base_video_id"] = base_id
            entry["video_id"] = f"{base_id}#m{idx}"
            entry["start_sec"] = start_sec
            entry["url"] = f"{base_url}&t={start_sec}s"
            entry["title"] = f"{title} [{label}]"
            entry["description"] = f"{label}\n{description}"
            entry["split_evidence"] = f"{evidence_source}:{label}(t={start_sec}s)"
            entries.append(entry)
        return entries

    # No valid split evidence: keep as 1 entry, flag if likely multi-match
    single = dict(video)
    single["base_video_id"] = base_id
    single.setdefault("start_sec", None)
    if (duration and duration >= 3300) or _MULTI_MATCH_TITLE_RE.search(title):
        dur_str = f"{int(duration)}s" if duration else "unknown"
        single["multi_match_note"] = (
            f"複数試合の可能性あり (duration={dur_str}, no match-boundary timestamps)"
        )
    return [single]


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

        raw_video = {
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
            "published_at": published_at,
            "thumbnail_url": thumbnail_url,
            "views": int(raw.get("view_count") or 0),
        }
        excluded, reason = detect_non_ranked_mode(raw_video["title"], raw_video["description"])
        if excluded:
            logger.info("Excluded non-ranked video %s (%s): %s", video_id, raw_video["title"], reason)
            print(f"[exclude] {video_id} | {reason} | {raw_video['title']}")
            continue
        videos.extend(split_multi_match_video(raw_video))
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
                pool.submit(
                    download_thumbnail,
                    v.get("base_video_id") or v["video_id"].split("#")[0],
                    v["thumbnail_url"],
                    thumb_dir,
                ): v
                for v in videos
            }
            for fut in as_completed(thumb_futures):
                v = thumb_futures[fut]
                path = fut.result()
                v["thumbnail_path"] = str(path) if path else None

    return videos
