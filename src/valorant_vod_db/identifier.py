"""Identify agent, map, player, and patch for collected Valorant VODs."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import yaml

from valorant_vod_db.dictionaries import (
    AGENT_ALIASES,
    MAP_ALIASES,
    PLAYER_ALIASES,
    match_dictionary,
)

_OCR_ENGINE = None


def _get_ocr_engine():
    """Lazily initialize RapidOCR engine if available."""
    global _OCR_ENGINE
    if _OCR_ENGINE is None:
        try:
            from rapidocr_onnxruntime import RapidOCR

            _OCR_ENGINE = RapidOCR()
        except Exception:
            _OCR_ENGINE = False
    return _OCR_ENGINE if _OCR_ENGINE is not False else None


def extract_thumbnail_ocr_text(thumbnail_path: str | Path | None) -> str:
    """Run local OCR on a thumbnail image and return concatenated text."""
    if not thumbnail_path:
        return ""
    path = Path(thumbnail_path)
    if not path.exists():
        return ""
    engine = _get_ocr_engine()
    if engine is None:
        return ""
    try:
        result, _ = engine(str(path))
        if not result:
            return ""
        return " ".join(item[1] for item in result if len(item) >= 2 and item[1])
    except Exception:
        return ""


def has_vision_api_key() -> bool:
    """Check whether a Gemini API key environment variable is configured (never reads value)."""
    return bool(os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"))


def identify_with_gemini_vision(thumbnail_path: str | Path) -> dict[str, str | None]:
    """Use Gemini Vision if an API key env var is present. Returns dict with agent/map."""
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        return {"agent": None, "map": None}

    try:
        import google.generativeai as genai
        from PIL import Image

        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-2.5-flash")
        img = Image.open(thumbnail_path)
        prompt = (
            "You are analyzing a Valorant YouTube thumbnail. "
            "Identify the Valorant Agent and Map shown in this thumbnail if clearly visible. "
            "Respond ONLY with valid JSON: {\"agent\": \"<AgentName or unknown>\", \"map\": \"<MapName or unknown>\"}."
        )
        resp = model.generate_content([prompt, img])
        text = (resp.text or "").strip()
        # Strip markdown fences if present
        if text.startswith("```"):
            text = text.strip("`").lstrip("json").strip()
        parsed = json.loads(text)
        agent = parsed.get("agent")
        vmap = parsed.get("map")
        return {
            "agent": agent if agent and agent.lower() != "unknown" else None,
            "map": vmap if vmap and vmap.lower() != "unknown" else None,
        }
    except Exception:
        return {"agent": None, "map": None}


def load_patch_table(patch_table_path: Path) -> list[dict[str, str]]:
    """Load patch release dates sorted ascending by release_date."""
    data = yaml.safe_load(patch_table_path.read_text(encoding="utf-8"))
    patches = data.get("patches", [])
    return sorted(patches, key=lambda p: p["release_date"])


def infer_patch(published_at: str, patch_table: list[dict[str, str]]) -> tuple[str, str, str]:
    """Infer Valorant patch from published_at. Returns (patch, confidence, evidence)."""
    if not published_at or published_at == "unknown" or len(published_at) < 10:
        return "unknown", "none", "published_at_unavailable"

    matched_patch: str | None = None
    matched_date: str | None = None
    for entry in patch_table:
        if entry["release_date"] <= published_at[:10]:
            matched_patch = entry["patch"]
            matched_date = entry["release_date"]
        else:
            break

    if not matched_patch:
        return "unknown", "none", f"published_at_before_earliest_patch({published_at})"

    # Confidence is always medium because upload date may lag behind match play date
    return (
        matched_patch,
        "medium",
        f"patch_table:{matched_patch}(release={matched_date},published={published_at[:10]})",
    )


def _identify_field_from_texts(
    title: str,
    description: str,
    ocr_text: str,
    aliases: dict[str, list[str]],
) -> tuple[str | None, str, str]:
    """Cascade dictionary match across title, description, and thumbnail OCR."""
    val, alias = match_dictionary(title, aliases)
    if val:
        return val, "high", f"title_match:{alias}"

    val, alias = match_dictionary(description, aliases)
    if val:
        return val, "medium", f"description_match:{alias}"

    if ocr_text:
        val, alias = match_dictionary(ocr_text, aliases)
        if val:
            return val, "medium", f"thumbnail_ocr:{alias}"

    return None, "none", ""


def identify_videos(
    videos: list[dict[str, Any]],
    patch_table_path: Path,
    pending_vision_path: Path | None = None,
    use_ocr: bool = True,
) -> list[dict[str, Any]]:
    """Run full identification pipeline on collected video metadata."""
    patch_table = load_patch_table(patch_table_path)
    vision_available = has_vision_api_key()
    pending_vision: list[dict[str, Any]] = []
    enriched: list[dict[str, Any]] = []

    for v in videos:
        title = v.get("title") or ""
        description = v.get("description") or ""
        thumb_path = v.get("thumbnail_path")
        ocr_text = extract_thumbnail_ocr_text(thumb_path) if use_ocr and thumb_path else ""

        # 1. Agent
        agent, agent_conf, agent_ev = _identify_field_from_texts(
            title, description, ocr_text, AGENT_ALIASES
        )
        # 2. Map
        vmap, map_conf, map_ev = _identify_field_from_texts(
            title, description, ocr_text, MAP_ALIASES
        )

        # Vision fallback if agent or map is still missing
        if (agent is None or vmap is None) and thumb_path:
            if vision_available:
                vis = identify_with_gemini_vision(thumb_path)
                if agent is None and vis.get("agent"):
                    agent = vis["agent"]
                    agent_conf = "medium"
                    agent_ev = "thumbnail_gemini_vision"
                if vmap is None and vis.get("map"):
                    vmap = vis["map"]
                    map_conf = "medium"
                    map_ev = "thumbnail_gemini_vision"

        if agent is None:
            agent = "unknown"
            agent_ev = (
                "no_match_in_title_desc_ocr; vision_api_key_not_configured"
                if not vision_available
                else "no_match_in_title_desc_ocr_or_vision"
            )
        if vmap is None:
            vmap = "unknown"
            map_ev = (
                "no_match_in_title_desc_ocr; vision_api_key_not_configured"
                if not vision_available
                else "no_match_in_title_desc_ocr_or_vision"
            )

        if (agent == "unknown" or vmap == "unknown") and not vision_available:
            pending_vision.append(
                {
                    "video_id": v["video_id"],
                    "title": title,
                    "thumbnail_path": thumb_path,
                    "thumbnail_url": v.get("thumbnail_url"),
                    "missing_fields": [
                        f for f, val in [("agent", agent), ("map", vmap)] if val == "unknown"
                    ],
                }
            )

        # 3. Player
        fixed_player = v.get("channel_fixed_player")
        if fixed_player:
            player = fixed_player
            player_conf = "high"
            player_ev = f"channel_fixed_player:{fixed_player}"
        else:
            p_val, p_conf, p_ev = _identify_field_from_texts(
                title, description, ocr_text, PLAYER_ALIASES
            )
            if p_val:
                player, player_conf, player_ev = p_val, p_conf, p_ev
            else:
                player = "unknown"
                player_conf = "none"
                player_ev = "no_player_match_in_title_desc_ocr"

        # 4. Patch
        patch, patch_conf, patch_ev = infer_patch(v.get("published_at", ""), patch_table)

        confidence_obj = {
            "agent": agent_conf,
            "map": map_conf,
            "player": player_conf,
            "patch": patch_conf,
            "rank_tier": "channel_level",
        }
        evidence_obj = {
            "agent": agent_ev,
            "map": map_ev,
            "player": player_ev,
            "patch": patch_ev,
            "rank_tier": f"channel_attribute:{v.get('channel_rank_tier', 'Immortal+')}",
            "ocr_excerpt": ocr_text[:200] if ocr_text else "",
        }
        if v.get("split_evidence"):
            evidence_obj["split_evidence"] = v["split_evidence"]
        if v.get("multi_match_note"):
            evidence_obj["multi_match_note"] = v["multi_match_note"]

        enriched.append(
            {
                "video_id": v["video_id"],
                "url": v["url"],
                "title": title,
                "channel": v["channel"],
                "player": player,
                "agent": agent,
                "map": vmap,
                "patch": patch,
                "published_at": v.get("published_at", "unknown"),
                "thumbnail_url": v.get("thumbnail_url", ""),
                "views": int(v.get("views") or 0),
                "start_sec": v.get("start_sec"),
                "confidence_json": json.dumps(confidence_obj, ensure_ascii=False),
                "source_evidence": json.dumps(evidence_obj, ensure_ascii=False),
            }
        )

    if pending_vision_path is not None:
        pending_vision_path.write_text(
            json.dumps(pending_vision, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    return enriched
