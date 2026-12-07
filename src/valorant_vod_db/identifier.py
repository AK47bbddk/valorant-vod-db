"""Identify agent, map, player, and patch for collected Valorant VODs."""

from __future__ import annotations

import json
import os
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Callable

import yaml

from valorant_vod_db.corrections import (
    apply_corrections_to_record,
    load_corrections,
    resolve_corrections_path,
)
from valorant_vod_db.dictionaries import (
    AGENT_ALIASES,
    AGENT_OR_MAP_TERMS,
    COMMON_WORD_PLAYER_ALIASES,
    MAP_ALIASES,
    PLAYER_ALIASES,
    _alias_matches,
    load_players_dictionary,
    load_teams_dictionary,
    match_dictionary,
)

CONFIDENCE_RANK: dict[str, int] = {"high": 3, "medium": 2, "low": 1, "none": 0}
STAGE_ORDER: dict[str, int] = {"baseline": 0, "stage1": 1, "stage2": 2, "stage3": 3}

_TWITCH_HANDLE_RE = re.compile(
    r"(?:https?://)?(?:www\.)?twitch\.tv/([A-Za-z0-9_]{2,25})(?:[/?#)\],.\s]|$)",
    re.IGNORECASE,
)
_X_HANDLE_RE = re.compile(
    r"(?:https?://)?(?:www\.)?(?:x\.com|twitter\.com)/([A-Za-z0-9_]{1,15})(?:[/?#)\],.\s]|$)",
    re.IGNORECASE,
)
_YT_HANDLE_RE = re.compile(
    r"(?:https?://)?(?:www\.)?youtube\.com/@([A-Za-z0-9_.-]{2,30})(?:[/?#)\],.\s]|$)",
    re.IGNORECASE,
)

_IGNORED_HANDLES: set[str] = {
    "valorant",
    "playvalorant",
    "valorantesports",
    "vct",
    "riotgames",
    "videos",
    "directory",
    "p",
    "downloads",
    "settings",
    "home",
    "explore",
    "search",
    "intent",
    "i",
    "share",
    "watch",
    "channel",
    "playlist",
    "shorts",
    "live",
    "about",
    "featured",
    "login",
    "signup",
    "privacy",
    "tos",
}

_LEFT_ANCHORS: tuple[str, ...] = (" - ", " | ", "】", "[", ": ", "｜")
_RIGHT_ANCHORS: tuple[str, ...] = (" - [", " [", " - ", " | ", " (", "｜", "の", " on ", " drops ")

_NON_PLAYER_CANDIDATES: set[str] = {
    "valorant",
    "radiant",
    "immortal",
    "gameplay",
    "vod",
    "full",
    "ranked",
    "match",
    "mvp",
    "matchmvp",
    "teammvp",
    "clutch",
    "ace",
    "pro",
    "pov",
    "highlights",
    "new",
    "insane",
    "carry",
    "unknown",
    "duelist",
    "controller",
    "initiator",
    "sentinel",
}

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


def fuse_field_candidates(
    candidates: list[dict[str, str]],
    min_confirm_confidence: str = "low",
) -> tuple[str, str, str, str, dict[str, Any] | None]:
    """Fuse multi-stage field candidates according to v1.3 specification.

    Rules:
    - Higher confidence wins; on tie, earlier stage wins.
    - If candidates disagree and none has 'high' confidence, return 'unknown'
      and report a conflict.
    - When min_confirm_confidence > 'low', candidates below the threshold cannot
      confirm a value on their own and are ignored if stronger candidates exist.

    Returns (value, confidence, evidence, winning_stage, conflict_detail).
    """
    min_rank = CONFIDENCE_RANK.get(min_confirm_confidence, 1)
    valid: list[dict[str, str]] = [
        c
        for c in candidates
        if c.get("value")
        and str(c["value"]).strip().lower() != "unknown"
        and CONFIDENCE_RANK.get(c.get("confidence", "none"), 0) > 0
    ]
    if not valid:
        return "unknown", "none", "no_match", "none", None

    strong_enough = [
        c for c in valid if CONFIDENCE_RANK.get(c.get("confidence", "none"), 0) >= min_rank
    ]
    if not strong_enough:
        best_low = min(
            valid,
            key=lambda c: (
                -CONFIDENCE_RANK.get(c.get("confidence", "none"), 0),
                STAGE_ORDER.get(c.get("stage", "stage3"), 99),
            ),
        )
        return (
            "unknown",
            "none",
            f"unconfirmed_{best_low.get('confidence', 'low')}:{best_low['value']}({best_low.get('evidence', '')})",
            "none",
            None,
        )
    valid = strong_enough

    distinct_vals: dict[str, str] = {}
    for c in valid:
        norm = str(c["value"]).strip().lower()
        distinct_vals.setdefault(norm, str(c["value"]).strip())

    if len(distinct_vals) == 1:
        winner = min(
            valid,
            key=lambda c: (
                -CONFIDENCE_RANK.get(c.get("confidence", "none"), 0),
                STAGE_ORDER.get(c.get("stage", "stage3"), 99),
            ),
        )
        return (
            winner["value"],
            winner["confidence"],
            winner["evidence"],
            winner.get("stage", "baseline"),
            None,
        )

    high_cands = [c for c in valid if c.get("confidence") == "high"]
    if high_cands:
        winner = min(
            high_cands,
            key=lambda c: STAGE_ORDER.get(c.get("stage", "stage3"), 99),
        )
        return (
            winner["value"],
            winner["confidence"],
            winner["evidence"],
            winner.get("stage", "baseline"),
            None,
        )

    # Disagreement where neither/none is 'high' -> keep unknown and record conflict
    summary = ", ".join(
        f"{c.get('stage', '?')}:{c['value']}({c['confidence']})" for c in valid
    )
    return (
        "unknown",
        "none",
        f"conflict:{summary}",
        "none",
        {"candidates": valid},
    )


def chapters_to_text(chapters: list[dict[str, Any]] | str | None) -> str:
    """Flatten chapters list or JSON string into searchable text."""
    if not chapters:
        return ""
    if isinstance(chapters, str):
        try:
            chapters = json.loads(chapters)
        except Exception:
            return chapters
    if not isinstance(chapters, list):
        return ""
    titles = [str(ch.get("title") or "") for ch in chapters if isinstance(ch, dict)]
    return " ".join(t for t in titles if t)


def extract_social_handles(text: str) -> list[tuple[str, str]]:
    """Extract (platform, normalized_handle) pairs from description URLs."""
    if not text:
        return []
    found: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()

    for platform, pattern in (
        ("twitch", _TWITCH_HANDLE_RE),
        ("x", _X_HANDLE_RE),
        ("youtube", _YT_HANDLE_RE),
    ):
        for match in pattern.finditer(text):
            handle = match.group(1).strip().lower()
            if not handle or handle in _IGNORED_HANDLES:
                continue
            key = (platform, handle)
            if key not in seen:
                seen.add(key)
                found.append(key)
    return found


def build_player_handles_dict(videos: list[dict[str, Any]]) -> dict[str, str]:
    """Auto-build unambiguous handle -> player dictionary from title-identified DB videos."""
    handle_players: dict[str, set[str]] = defaultdict(set)
    handle_channels_unknown: dict[str, Counter[str]] = defaultdict(Counter)

    for v in videos:
        desc = v.get("description") or ""
        if not desc:
            continue
        player = v.get("player") or "unknown"
        channel = v.get("channel") or ""
        ev_raw = v.get("source_evidence")
        ev_player = ""
        if isinstance(ev_raw, str) and ev_raw:
            try:
                ev_player = str(json.loads(ev_raw).get("player") or "")
            except Exception:
                ev_player = ""
        elif isinstance(ev_raw, dict):
            ev_player = str(ev_raw.get("player") or "")

        # Spec: build mapping from title-identified players (or channel fixed player)
        is_title_id = player != "unknown" and (
            not ev_player
            or "title_match:" in ev_player
            or "channel_fixed_player:" in ev_player
        )
        aliases = [a.lower().replace(" ", "") for a in PLAYER_ALIASES.get(player, [player])]
        if player != "unknown":
            aliases.append(player.lower())

        for platform, handle in extract_social_handles(desc):
            key = f"{platform}/{handle}"
            if is_title_id:
                if any((len(a) >= 3 and a in handle) or (len(a) < 3 and a == handle) for a in aliases):
                    handle_players[key].add(player)
            elif player == "unknown":
                handle_channels_unknown[key][channel] += 1

    result: dict[str, str] = {}
    for key, players in sorted(handle_players.items()):
        if len(players) != 1:
            continue
        # Exclude handles that appear repeatedly on unknown-player videos in a channel
        # (strong indicator of the aggregator channel's own social link)
        max_unknown_in_ch = max(handle_channels_unknown[key].values(), default=0)
        if max_unknown_in_ch >= 3:
            continue
        result[key] = next(iter(players))
    return result


def save_player_handles(handles_map: dict[str, str], path: Path) -> None:
    """Persist player handle dictionary to YAML."""
    payload = {
        "description": "Auto-generated mapping from social handles (twitch/x/youtube) to player names.",
        "handles": dict(sorted(handles_map.items())),
    }
    path.write_text(
        yaml.safe_dump(payload, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )


def load_player_handles(path: Path) -> dict[str, str]:
    """Load player handle dictionary from YAML if present."""
    if not path.exists():
        return {}
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    handles = data.get("handles") or {}
    return {str(k).lower(): str(v) for k, v in handles.items()}


def match_player_handle(
    description: str, handles_map: dict[str, str]
) -> tuple[str | None, str | None]:
    """Match social handles in description against player_handles dictionary."""
    if not description or not handles_map:
        return None, None
    matched_players: dict[str, str] = {}
    for platform, handle in extract_social_handles(description):
        key = f"{platform}/{handle}"
        if key in handles_map:
            matched_players[handles_map[key]] = key
    if len(matched_players) == 1:
        player, key = next(iter(matched_players.items()))
        return player, key
    return None, None


def _find_player_span_in_title(title: str, player: str) -> tuple[int, int] | None:
    """Find the character span (start, end) of an identified player in title."""
    aliases = PLAYER_ALIASES.get(player, [player.lower()])
    lower_title = title.lower()
    for alias in aliases:
        if not _alias_matches(title, alias):
            continue
        if alias.isascii():
            pattern = r"(?<![a-z0-9])" + re.escape(alias.lower()) + r"(?![a-z0-9])"
            m = re.search(pattern, lower_title)
            if m:
                return m.start(), m.end()
        else:
            idx = lower_title.find(alias.lower())
            if idx != -1:
                return idx, idx + len(alias)
    return None


def _extract_title_anchors(title: str, start: int, end: int) -> tuple[str, str] | None:
    """Extract nearest structural (left_anchor, right_anchor) around a player span."""
    prefix = title[:start]
    # Allow a single short team tag token right before player (e.g. 'M8 ', 'SEN ', 'EU10位 ')
    team_prefix_m = re.search(r"(?:[A-Za-z0-9]{2,5}|(?:EU|NA|APAC|KR|JP)\d*位)\s+$", prefix)
    anchor_search_prefix = prefix[: team_prefix_m.start()] if team_prefix_m else prefix

    left_anchor = "^"
    best_left_pos = -1
    for la in _LEFT_ANCHORS:
        pos = anchor_search_prefix.rfind(la)
        if pos != -1 and pos + len(la) > best_left_pos:
            if anchor_search_prefix[pos + len(la) :].strip() == "":
                best_left_pos = pos + len(la)
                left_anchor = la
    if left_anchor == "^" and anchor_search_prefix.strip() != "":
        return None

    suffix = title[end:]
    right_anchor = "$"
    best_right_pos = len(suffix) + 1
    for ra in _RIGHT_ANCHORS:
        pos = suffix.find(ra)
        if pos != -1 and pos < best_right_pos:
            if suffix[:pos].strip() == "":
                best_right_pos = pos
                right_anchor = ra
    if right_anchor == "$" and suffix.strip() != "":
        return None

    return left_anchor, right_anchor


def _clean_extracted_player(raw: str) -> str | None:
    """Normalize and validate an extracted player candidate from a title template."""
    cand = raw.strip()
    if not cand:
        return None
    cand = re.sub(r"^(?:EU|NA|APAC|KR|JP)\d*位\s*", "", cand)
    team_m = re.match(r"^[A-Z0-9]{2,5}\s+([A-Za-z0-9_.-]{2,25})$", cand)
    if team_m:
        cand = team_m.group(1)

    if not (2 <= len(cand) <= 25) or len(cand.split()) > 2:
        return None
    low = cand.lower()
    if low in _NON_PLAYER_CANDIDATES:
        return None
    if match_dictionary(cand, AGENT_ALIASES)[0] is not None:
        return None
    if match_dictionary(cand, MAP_ALIASES)[0] is not None:
        return None
    canon, _ = match_dictionary(cand, PLAYER_ALIASES)
    return canon or cand


def apply_title_template(title: str, template: dict[str, str]) -> str | None:
    """Apply a learned (left_anchor, right_anchor) template to extract player name."""
    left_anchor = template["left_anchor"]
    right_anchor = template["right_anchor"]

    if left_anchor == "^":
        start_idx = 0
    else:
        pos = title.rfind(left_anchor)
        if pos == -1:
            return None
        start_idx = pos + len(left_anchor)

    rest = title[start_idx:]
    if right_anchor == "$":
        raw_slot = rest
    else:
        rpos = rest.find(right_anchor)
        if rpos == -1:
            return None
        raw_slot = rest[:rpos]

    return _clean_extracted_player(raw_slot)


def learn_channel_title_templates(videos: list[dict[str, Any]]) -> dict[str, dict[str, str]]:
    """Learn unique per-channel title templates from identified videos.

    Channels where the title pattern is not unique are excluded.
    """
    by_channel: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for v in videos:
        by_channel[v.get("channel") or ""].append(v)

    templates: dict[str, dict[str, str]] = {}
    for ch, items in by_channel.items():
        if not ch:
            continue
        anchors_found: list[tuple[str, str, str]] = []
        identified_with_title = 0
        for v in items:
            player = v.get("player") or "unknown"
            title = v.get("title") or ""
            if player == "unknown":
                continue
            span = _find_player_span_in_title(title, player)
            if not span:
                continue
            identified_with_title += 1
            anch = _extract_title_anchors(title, span[0], span[1])
            if anch is not None:
                anchors_found.append((anch[0], anch[1], player))

        if identified_with_title < 2 or len(anchors_found) != identified_with_title:
            continue

        distinct_anchors = {(la, ra) for la, ra, _ in anchors_found}
        if len(distinct_anchors) != 1:
            continue

        la, ra = next(iter(distinct_anchors))
        tmpl = {"left_anchor": la, "right_anchor": ra}

        all_ok = True
        for v in items:
            player = v.get("player") or "unknown"
            title = v.get("title") or ""
            if player == "unknown" or not _find_player_span_in_title(title, player):
                continue
            extracted = apply_title_template(title, tmpl)
            if not extracted or extracted.lower() != player.lower():
                all_ok = False
                break
        if all_ok:
            templates[ch] = tmpl

    return templates


_AGENT_DESC_BOILERPLATE_SECTION_RE = re.compile(
    r"^\s*(?:settings\s*(?:&|and)\s*info|pc\s*specs?|specs?|gear|peripherals?|setup|equipment|"
    r"socials?|social\s*links?|links?|credits?|sponsors?|timestamps?|chapters?|"
    r"使用デバイス|使用機材|設定|クレジット|スポンサー)\s*[:：]\s*$",
    re.IGNORECASE,
)
_AGENT_DESC_LINE_LABEL_RE = re.compile(
    r"^\s*[-*•]?\s*(?:mouse|mousepad|keyboard|headset|earbuds|iem|monitor|mic|microphone|webcam|chair|"
    r"sens|sensitivity|dpi|edpi|polling|crosshair|res|resolution|aspect|fov|gpu|cpu|ram|pc|"
    r"credit|credits|edited\s+by|video\s+edited\s+by|thumbnail(?:\s+by)?|music|bgm|sponsor|sponsored|"
    r"contact|email|business|twitch|twitter|instagram|tiktok|discord|youtube|scoreboard|tracker|"
    r"マウス|キーボード|マウスパッド|ヘッドセット|モニター|感度|クロスヘア|解像度|機材|デバイス|周辺機器|"
    r"クレジット|スポンサー|提供|連絡先|お仕事の依頼|使用bgm)\s*[:：]",
    re.IGNORECASE,
)
_AGENT_DESC_GEAR_BRAND_RE = re.compile(
    r"(?:\b(?:razer|logitech|zowie|finalmouse|lamzu|pulsar|wlmouse|wooting|steelseries|hyperx|"
    r"corsair|benq|artisan|skypad|wallhack|vaxee|endgame|nuphy|keychron|deathadder|superlight|"
    r"viper\s+(?:mini|v[234]|pro|ultimate|8khz|wired|wireless))\b|"
    r"マウス|キーボード|マウスパッド|クロスヘア|周辺機器|使用デバイス)",
    re.IGNORECASE,
)
_AGENT_DESC_SOCIAL_BOILERPLATE_RE = re.compile(
    r"(?:twitch\.tv/|x\.com/|twitter\.com/|youtube\.com/@|instagram\.com/|tiktok\.com/|discord\.gg/|"
    r"tracker\.gg/|playvalorant\.com|subscribe\s+for\s+more|like\s+and\s+subscribe|"
    r"sponsored\s+by|use\s+code\s+|affiliate\s+link)",
    re.IGNORECASE,
)
_AGENT_DESC_INLINE_GEAR_RE = re.compile(
    r"(?:\b(?:mouse|keyboard|mousepad|sens|sensitivity|dpi|edpi|crosshair|razer|logitech|zowie|"
    r"lamzu|finalmouse|wooting|gear|peripherals?|specs?|mini|v[234]\s*pro|8khz|wireless|wired)\b|"
    r"マウス|キーボード|感度|クロスヘア|機材|デバイス)",
    re.IGNORECASE,
)
_URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)
_HASHTAG_RE = re.compile(r"(?<!\w)#[A-Za-z0-9_\u3040-\u30ff\u4e00-\u9fff]+")

_NON_AGENT_TITLE_PHRASES_RE = re.compile(
    r"(?:\bmap\s+veto\b|\bveto\s+(?:phase|system|process|maps?)\b|\bban/?veto\b|"
    r"\bfade\s+(?:away|out|in|to\s+black|into)\b|\bhush\s+(?:up|now|hush)\b|"
    r"\bsage\s+mode\b|\biso\s+\d+\b)",
    re.IGNORECASE,
)
_TITLE_OPPONENT_PREFIX_RE = re.compile(
    r"(?:\b(?:vs\.?|versus|against|ft\.?|feat\.?)|w/)\s+(?:\S+\s+){0,2}$",
    re.IGNORECASE,
)
_TITLE_POV_PREFIX_RE = re.compile(
    r"(?:\b(?:plays?|playing|locks?\s+in|locked\s+in|picks?|picked|on|with)\s+|\bde\s+)$",
    re.IGNORECASE,
)
_TITLE_POV_SUFFIX_RE = re.compile(
    r"^\s+(?:pov|gameplay|vod|masterclass|tech|on\s+(?:ascent|bind|haven|split|icebox|breeze|fracture|pearl|lotus|sunset|abyss|corrode|summit))\b",
    re.IGNORECASE,
)
_TITLE_MAIN_SUFFIX_RE = re.compile(r"^\s+main\b", re.IGNORECASE)


def clean_description_for_agent_match(description: str) -> str:
    """Strip gear/settings, social links, hashtags, and boilerplate sections from description."""
    if not description:
        return ""
    kept_lines: list[str] = []
    in_boilerplate_section = False
    for raw_line in description.splitlines():
        line = _URL_RE.sub(" ", raw_line)
        line = _HASHTAG_RE.sub(" ", line).strip()
        if not line:
            in_boilerplate_section = False
            continue
        if _AGENT_DESC_BOILERPLATE_SECTION_RE.match(line):
            in_boilerplate_section = True
            continue
        if in_boilerplate_section:
            continue
        if (
            _AGENT_DESC_LINE_LABEL_RE.match(line)
            or _AGENT_DESC_GEAR_BRAND_RE.search(line)
            or _AGENT_DESC_SOCIAL_BOILERPLATE_RE.search(line)
        ):
            continue
        kept_lines.append(line)
    return "\n".join(kept_lines)


def _find_all_alias_spans(text: str, aliases_map: dict[str, list[str]]) -> list[tuple[int, int, str, str]]:
    """Find all (start, end, canonical, alias) spans in text, resolving overlaps by longest match."""
    if not text:
        return []
    low = text.lower()
    raw_spans: list[tuple[int, int, str, str]] = []
    for canonical, aliases in aliases_map.items():
        for alias in aliases:
            a_low = alias.lower()
            if alias.isascii():
                pat = r"(?<![a-z0-9])" + re.escape(a_low) + r"(?![a-z0-9])"
            else:
                pat = re.escape(a_low)
            for m in re.finditer(pat, low):
                raw_spans.append((m.start(), m.end(), canonical, alias))
    raw_spans.sort(key=lambda x: (x[0], -(x[1] - x[0])))
    deduped: list[tuple[int, int, str, str]] = []
    last_end = -1
    for span in raw_spans:
        if span[0] >= last_end:
            deduped.append(span)
            last_end = span[1]
    return deduped


def match_agent_from_description(description: str) -> tuple[str | None, str | None]:
    """Match an agent in description after stripping gear/settings/social/template context."""
    cleaned = clean_description_for_agent_match(description)
    if not cleaned:
        return None, None
    for start, end, canonical, alias in _find_all_alias_spans(cleaned, AGENT_ALIASES):
        window = cleaned[max(0, start - 40) : min(len(cleaned), end + 40)]
        if _AGENT_DESC_INLINE_GEAR_RE.search(window):
            continue
        return canonical, alias
    return None, None


def match_agent_from_title(title: str) -> tuple[str | None, str | None]:
    """Match POV agent in title, prioritizing POV positions and excluding opponent/idiom mentions."""
    if not title:
        return None, None
    masked = _NON_AGENT_TITLE_PHRASES_RE.sub(lambda m: " " * len(m.group(0)), title)
    spans = _find_all_alias_spans(masked, AGENT_ALIASES)
    if not spans:
        return None, None

    opp_paren_ranges = [(m.start(), m.end()) for m in _OPPONENT_PAREN_RE.finditer(masked)]
    best: tuple[int, int, str, str] | None = None
    for start, end, canonical, alias in spans:
        score = 0
        if any(ps <= start and end <= pe for ps, pe in opp_paren_ranges):
            score -= 100

        # Check local segment (since last ' - ' or ' | ') for opponent/partner prefixes
        seg_start = max(masked.rfind(" - ", 0, start), masked.rfind(" | ", 0, start))
        local_left = masked[seg_start + 3 if seg_start >= 0 else 0 : start]
        if _TITLE_OPPONENT_PREFIX_RE.search(local_left):
            score -= 100

        right = masked[end:]
        if _TITLE_MAIN_SUFFIX_RE.match(right):
            score -= 50

        if _TITLE_POV_PREFIX_RE.search(local_left):
            score += 40
        if _TITLE_POV_SUFFIX_RE.match(right):
            score += 30
        if seg_start >= 0:
            score += 20

        cand = (score, -start, canonical, alias)
        if best is None or cand > best:
            best = cand

    if best is None or best[0] <= -50:
        return None, None
    return best[2], best[3]


def _identify_field_from_texts(
    title: str,
    description: str,
    ocr_text: str,
    aliases: dict[str, list[str]],
    chapters_text: str = "",
    is_agent: bool = False,
) -> list[dict[str, str]]:
    """Collect multi-source text candidates for a field (Stage 1)."""
    candidates: list[dict[str, str]] = []

    if is_agent:
        val, alias = match_agent_from_title(title)
    else:
        val, alias = match_dictionary(title, aliases)
    if val:
        candidates.append(
            {
                "value": val,
                "confidence": "high",
                "evidence": f"title_match:{alias}",
                "stage": "baseline",
            }
        )

    if is_agent:
        val, alias = match_agent_from_description(description)
        desc_conf = "low"
    else:
        val, alias = match_dictionary(description, aliases)
        desc_conf = "medium"
    if val:
        candidates.append(
            {
                "value": val,
                "confidence": desc_conf,
                "evidence": f"description_match:{alias}",
                "stage": "baseline",
            }
        )

    if chapters_text:
        val, alias = match_dictionary(chapters_text, aliases)
        if val:
            candidates.append(
                {
                    "value": val,
                    "confidence": "medium",
                    "evidence": f"stage1:chapters_match:{alias}",
                    "stage": "stage1",
                }
            )

    if ocr_text:
        val, alias = match_dictionary(ocr_text, aliases)
        if val:
            candidates.append(
                {
                    "value": val,
                    "confidence": "medium",
                    "evidence": f"thumbnail_ocr:{alias}",
                    "stage": "baseline",
                }
            )

    return candidates


_REGION_TAG_RE = re.compile(
    r"\[(?:EU|APAC|NA|KR|JP|EMEA|CN|AMERICAS|LATAM|BR|PACIFIC|CHINA)\]",
    re.IGNORECASE,
)
_BRACKET_META_RE = re.compile(r"\[[^\]]+\]")
_OPPONENT_PAREN_RE = re.compile(
    r"\(\s*(?:vs\.?|versus|against|ft\.?|feat\.?|featuring|with|w/)\b[^)]*\)",
    re.IGNORECASE,
)
_GUEST_CLAUSE_RE = re.compile(
    r"(?:"
    r"(?<![a-z0-9])(?:ft\.|feat\.|featuring)(?=\s|$|[:\-/])"
    r"|(?<!\d\s)(?<![a-z0-9])(?:ft|feat)(?=\s+[A-Za-z0-9_])"
    r"|(?<![a-z0-9])w/(?=\s*[A-Za-z0-9_])"
    r")"
    r"(?:[^|\uff5c\[\]#\n()]|\([^)]*\))*?"
    r"(?=\s+(?:-|—|\||｜)\s+|\s*[\[\]#\)]|$)",
    re.IGNORECASE,
)
_WITH_TRIGGER_RE = re.compile(r"(?<![a-z0-9])with(?=\s+)", re.IGNORECASE)
_CONTEXT_COOCCUR_RE = re.compile(
    r"\b(kills?|frags?|mvp|radiant|immortal|gameplay|vod|clutch|ace|ranked)\b",
    re.IGNORECASE,
)
_PRECEDING_OPPONENT_WORDS = frozenset({"vs", "versus", "against", "ft", "feat", "featuring", "with", "w/"})


def _clean_token_v14(token: str) -> str:
    """Strip surrounding punctuation and trailing possessive suffix from a token."""
    cleaned = token.strip(",!?:;|()[]#\"'\u300c\u300d\u3010\u3011")
    if cleaned.lower().endswith(("'s", "\u2019s")) and len(cleaned) > 2:
        cleaned = cleaned[:-2]
    return cleaned


def normalize_player_token(
    token: str, player_lookup: dict[str, str]
) -> tuple[str | None, str | None]:
    """Normalize a token (case-insensitive, strip FPS suffix) and lookup in players.yaml."""
    cleaned = _clean_token_v14(token)
    if not cleaned:
        return None, None
    low = cleaned.lower()
    if low in player_lookup:
        return player_lookup[low], cleaned
    if low.endswith("fps") and len(low) > 4 and low[:-3] in player_lookup:
        return player_lookup[low[:-3]], cleaned
    return None, None


def _extract_cooccur_context(text: str) -> str | None:
    """Return co-occurring Valorant context label (agent name or gameplay keyword) if present."""
    agent, _ = match_dictionary(text, AGENT_ALIASES)
    if agent:
        return f"agent:{agent}"
    m = _CONTEXT_COOCCUR_RE.search(text)
    if m:
        return m.group(1)
    return None


def _dedup_v14_candidates(cands: list[dict[str, str]]) -> list[dict[str, str]]:
    """Deduplicate candidates by case-insensitive player value, preserving order."""
    seen: set[str] = set()
    out: list[dict[str, str]] = []
    for c in cands:
        key = c["value"].lower()
        if key not in seen:
            seen.add(key)
            out.append(c)
    return out


def _build_known_player_lookup(
    player_lookup: dict[str, str] | None = None,
) -> dict[str, str]:
    merged: dict[str, str] = {}
    for canonical, aliases in PLAYER_ALIASES.items():
        merged[canonical.lower()] = canonical
        for a in aliases:
            merged[a.lower()] = canonical
    if player_lookup:
        merged.update(player_lookup)
    return merged


def _strip_with_guest_clauses(
    text: str,
    known_players: dict[str, str],
    team_lookup: dict[str, str],
) -> str:
    """Strip targeted 'with <guest_player(s)>' spans without cutting general English 'with'."""
    if not text or not known_players:
        return text

    out_parts: list[str] = []
    pos = 0
    for m in _WITH_TRIGGER_RE.finditer(text):
        if m.start() < pos:
            continue
        rest = text[m.end() :]
        # Tokenize rest into (start_in_rest, end_in_rest, raw_token)
        toks = [(tm.start(), tm.end(), tm.group(0)) for tm in re.finditer(r"\S+", rest)]
        if not toks:
            continue

        def _is_guest_player_tok(raw_tok: str, allow_common: bool = False) -> bool:
            cleaned = _clean_token_v14(raw_tok)
            if not cleaned:
                return False
            low = cleaned.lower()
            if low in AGENT_OR_MAP_TERMS:
                return False
            if not allow_common and low in COMMON_WORD_PLAYER_ALIASES:
                return False
            if low in known_players:
                return True
            if low.endswith("fps") and len(low) > 4 and low[:-3] in known_players:
                return True
            return False

        def _consume_guest_entity(idx: int) -> int | None:
            if idx >= len(toks):
                return None
            # Try team (1..3 tokens) + player
            for k in (3, 2, 1):
                if idx + k < len(toks):
                    cand_t = " ".join(_clean_token_v14(toks[idx + j][2]) for j in range(k)).lower()
                    if cand_t in team_lookup and _is_guest_player_tok(toks[idx + k][2], allow_common=True):
                        return idx + k + 1
            # Single player token (strictly non-common-word)
            if _is_guest_player_tok(toks[idx][2], allow_common=False):
                return idx + 1
            return None

        end_idx = _consume_guest_entity(0)
        if end_idx is None:
            continue

        # Continue consuming chained guest players separated by ',', '&', 'and', '+'
        while end_idx < len(toks):
            prev_raw = toks[end_idx - 1][2]
            next_tok = toks[end_idx][2]
            next_low = next_tok.lower()
            if next_low in {"&", "and", "+"}:
                nxt_end = _consume_guest_entity(end_idx + 1)
                if nxt_end is not None:
                    end_idx = nxt_end
                    continue
            elif prev_raw.endswith(","):
                nxt_end = _consume_guest_entity(end_idx)
                if nxt_end is not None:
                    end_idx = nxt_end
                    continue
            break

        strip_end = m.end() + toks[end_idx - 1][1]
        out_parts.append(text[pos : m.start()])
        out_parts.append(" ")
        pos = strip_end

    out_parts.append(text[pos:])
    return "".join(out_parts)


def strip_guest_player_clauses(
    text: str,
    player_lookup: dict[str, str] | None = None,
    team_lookup: dict[str, str] | None = None,
) -> str:
    """Remove guest/opponent clauses (ft./feat./featuring/w/ and targeted 'with <player>') for POV detection."""
    if not text:
        return ""
    cleaned = _OPPONENT_PAREN_RE.sub(" ", text)
    cleaned = _GUEST_CLAUSE_RE.sub(" ", cleaned)
    known_players = _build_known_player_lookup(player_lookup)
    cleaned = _strip_with_guest_clauses(cleaned, known_players, team_lookup or {})
    return re.sub(r"  +", " ", cleaned)


def match_player_aliases_text(
    text: str,
    player_lookup: dict[str, str] | None = None,
    team_lookup: dict[str, str] | None = None,
    strip_guests: bool = True,
) -> tuple[str | None, str | None]:
    """Match PLAYER_ALIASES in text, stripping guest clauses and picking the earliest span."""
    if not text:
        return None, None
    target = (
        strip_guest_player_clauses(text, player_lookup, team_lookup)
        if strip_guests
        else text
    )
    spans = _find_all_alias_spans(target, PLAYER_ALIASES)
    if not spans:
        return None, None
    _, _, canonical, alias = spans[0]
    return canonical, alias


def match_player_v14_text(
    text: str,
    player_lookup: dict[str, str],
    team_lookup: dict[str, str],
    source: str = "title",
) -> list[dict[str, str]]:
    """Apply v1.4 player/team matching rules (Patterns 1, 2, 3) to title or description text."""
    if not text or not player_lookup:
        return []

    conf = "high" if source == "title" else "medium"
    t_no_region = _REGION_TAG_RE.sub(" ", text)
    t_no_opponent = strip_guest_player_clauses(t_no_region, player_lookup, team_lookup)
    # Strip bracketed metadata (e.g. [ Bind - Neon ]) before ' - ' splitting so brackets aren't split
    t_for_dash = _BRACKET_META_RE.sub(" ", t_no_opponent)

    structural: list[dict[str, str]] = []

    # Pattern 1: segment after ' - ' -> [team] + player or player
    if " - " in t_for_dash:
        for seg in t_for_dash.split(" - ")[1:]:
            toks = [_clean_token_v14(x) for x in seg.strip().split() if _clean_token_v14(x)]
            if not toks:
                continue
            matched_team: str | None = None
            rest_idx = 0
            for k in (3, 2, 1):
                if len(toks) > k:
                    cand_t = " ".join(toks[:k]).lower()
                    if cand_t in team_lookup:
                        matched_team = team_lookup[cand_t]
                        rest_idx = k
                        break
            if matched_team and rest_idx < len(toks):
                p, raw_p = normalize_player_token(toks[rest_idx], player_lookup)
                if p and raw_p:
                    structural.append(
                        {
                            "value": p,
                            "confidence": conf,
                            "evidence": f"v1.4:{source}_dash_team_player:{matched_team} {raw_p}",
                            "stage": "stage1",
                            "pattern": "pattern1",
                        }
                    )
                    continue
            p, raw_p = normalize_player_token(toks[0], player_lookup)
            if p and raw_p and raw_p.lower() not in AGENT_OR_MAP_TERMS:
                structural.append(
                    {
                        "value": p,
                        "confidence": conf,
                        "evidence": f"v1.4:{source}_dash_player:{raw_p}",
                        "stage": "stage1",
                        "pattern": "pattern1",
                    }
                )

    # Pattern 2: team + player without hyphen anywhere in text
    toks_all = [_clean_token_v14(x) for x in t_no_opponent.split() if _clean_token_v14(x)]
    for i in range(len(toks_all)):
        if i > 0 and toks_all[i - 1].lower().rstrip(".") in _PRECEDING_OPPONENT_WORDS:
            continue
        for k in (3, 2, 1):
            if i + k < len(toks_all):
                cand_t = " ".join(toks_all[i : i + k]).lower()
                if cand_t in team_lookup:
                    p, raw_p = normalize_player_token(toks_all[i + k], player_lookup)
                    if p and raw_p:
                        structural.append(
                            {
                                "value": p,
                                "confidence": conf,
                                "evidence": f"v1.4:{source}_team_player:{team_lookup[cand_t]} {raw_p}",
                                "stage": "stage1",
                                "pattern": "pattern2",
                            }
                        )
                        break

    if structural:
        return _dedup_v14_candidates(structural)

    # Pattern 3: standalone player name (common-word collisions require co-occurring context)
    solo: list[dict[str, str]] = []
    ctx = _extract_cooccur_context(t_no_region)
    for i, tok in enumerate(toks_all):
        if i > 0 and toks_all[i - 1].lower().rstrip(".") in _PRECEDING_OPPONENT_WORDS:
            continue
        p, raw_p = normalize_player_token(tok, player_lookup)
        if not p or not raw_p:
            continue
        low_raw = raw_p.lower()
        low_canon = p.lower()
        if low_raw in AGENT_OR_MAP_TERMS or low_canon in AGENT_OR_MAP_TERMS:
            continue
        if low_raw in COMMON_WORD_PLAYER_ALIASES or low_canon in COMMON_WORD_PLAYER_ALIASES:
            if ctx:
                solo.append(
                    {
                        "value": p,
                        "confidence": conf,
                        "evidence": f"v1.4:{source}_player_solo_context:{raw_p}(cooccur={ctx})",
                        "stage": "stage1",
                        "pattern": "pattern3_context",
                    }
                )
            continue
        solo.append(
            {
                "value": p,
                "confidence": conf,
                "evidence": f"v1.4:{source}_player_solo:{raw_p}",
                "stage": "stage1",
                "pattern": "pattern3",
            }
        )
    return _dedup_v14_candidates(solo)


def identify_videos(
    videos: list[dict[str, Any]],
    patch_table_path: Path,
    pending_vision_path: Path | None = None,
    use_ocr: bool = True,
    player_handles_path: Path | None = None,
    players_path: Path = Path("players.yaml"),
    teams_path: Path = Path("teams.yaml"),
    corrections_path: Path | None = None,
) -> list[dict[str, Any]]:
    """Run full identification pipeline (Stage 1 + optional Vision + Fusion) on videos."""
    patch_table = load_patch_table(patch_table_path)
    vision_available = has_vision_api_key()
    handles_map = load_player_handles(player_handles_path) if player_handles_path else {}
    player_lookup = load_players_dictionary(players_path)["lookup"]
    team_lookup = load_teams_dictionary(teams_path)["lookup"]
    corrections = load_corrections(corrections_path) if corrections_path is not None else {}

    pre_player_rows: list[dict[str, Any]] = []
    for v in videos:
        title = v.get("title") or ""
        fixed = v.get("channel_fixed_player")
        p_val = (
            fixed
            or match_player_aliases_text(title, player_lookup, team_lookup)[0]
            or "unknown"
        )
        pre_player_rows.append(
            {
                "channel": v.get("channel", ""),
                "title": strip_guest_player_clauses(title, player_lookup, team_lookup),
                "player": p_val,
            }
        )
    channel_templates = learn_channel_title_templates(pre_player_rows)

    pending_vision: list[dict[str, Any]] = []
    enriched: list[dict[str, Any]] = []

    for v in videos:
        title = v.get("title") or ""
        description = v.get("description") or ""
        chapters_raw = v.get("chapters") or v.get("chapters_json") or []
        chapters_text = chapters_to_text(chapters_raw)
        thumb_path = v.get("thumbnail_path")
        ocr_text = extract_thumbnail_ocr_text(thumb_path) if use_ocr and thumb_path else ""

        agent_cands = _identify_field_from_texts(
            title, description, ocr_text, AGENT_ALIASES, chapters_text=chapters_text, is_agent=True
        )
        map_cands = _identify_field_from_texts(
            title, description, ocr_text, MAP_ALIASES, chapters_text=chapters_text
        )

        player_cands: list[dict[str, str]] = []
        fixed_player = v.get("channel_fixed_player")
        if fixed_player:
            player_cands.append(
                {
                    "value": fixed_player,
                    "confidence": "high",
                    "evidence": f"channel_fixed_player:{fixed_player}",
                    "stage": "baseline",
                }
            )
        else:
            player_title = strip_guest_player_clauses(title, player_lookup, team_lookup)
            player_desc = strip_guest_player_clauses(description, player_lookup, team_lookup)
            v14_title_cands = match_player_v14_text(
                title, player_lookup, team_lookup, source="title"
            )
            player_cands.extend(v14_title_cands)
            if not v14_title_cands and description:
                player_cands.extend(
                    match_player_v14_text(
                        description, player_lookup, team_lookup, source="description"
                    )
                )
            has_structural_v14 = any(
                c.get("pattern") in ("pattern1", "pattern2") for c in v14_title_cands
            )
            alias_cands = _identify_field_from_texts(
                "" if has_structural_v14 else player_title,
                player_desc,
                ocr_text,
                PLAYER_ALIASES,
                chapters_text=chapters_text,
            )
            if not has_structural_v14 and player_title:
                # Prefer earliest alias in guest-stripped title over dict definition order
                earliest_val, earliest_alias = match_player_aliases_text(
                    player_title, player_lookup, team_lookup, strip_guests=False
                )
                if earliest_val:
                    alias_cands = [
                        c for c in alias_cands if not c["evidence"].startswith("title_match:")
                    ]
                    alias_cands.insert(
                        0,
                        {
                            "value": earliest_val,
                            "confidence": "high",
                            "evidence": f"title_match:{earliest_alias}",
                            "stage": "baseline",
                        },
                    )
            player_cands.extend(alias_cands)
            h_player, h_key = match_player_handle(description, handles_map)
            if h_player:
                player_cands.append(
                    {
                        "value": h_player,
                        "confidence": "medium",
                        "evidence": f"stage1:description_handle:{h_key}",
                        "stage": "stage1",
                    }
                )
            ch = v.get("channel") or ""
            if ch in channel_templates:
                t_player = apply_title_template(player_title, channel_templates[ch])
                if t_player:
                    player_cands.append(
                        {
                            "value": t_player,
                            "confidence": "medium",
                            "evidence": f"stage1:title_template:{ch}",
                            "stage": "stage1",
                        }
                    )

        agent_pre, _, _, _, _ = fuse_field_candidates(agent_cands, min_confirm_confidence="medium")
        map_pre, _, _, _, _ = fuse_field_candidates(map_cands)
        if (agent_pre == "unknown" or map_pre == "unknown") and thumb_path and vision_available:
            vis = identify_with_gemini_vision(thumb_path)
            if agent_pre == "unknown" and vis.get("agent"):
                agent_cands.append(
                    {
                        "value": str(vis["agent"]),
                        "confidence": "medium",
                        "evidence": "stage2:thumbnail_gemini_vision",
                        "stage": "stage2",
                    }
                )
            if map_pre == "unknown" and vis.get("map"):
                map_cands.append(
                    {
                        "value": str(vis["map"]),
                        "confidence": "medium",
                        "evidence": "stage2:thumbnail_gemini_vision",
                        "stage": "stage2",
                    }
                )

        agent, agent_conf, agent_ev, agent_stage, agent_conflict = fuse_field_candidates(
            agent_cands, min_confirm_confidence="medium"
        )
        vmap, map_conf, map_ev, map_stage, map_conflict = fuse_field_candidates(map_cands)
        player, player_conf, player_ev, player_stage, player_conflict = fuse_field_candidates(
            player_cands
        )

        if agent == "unknown" and not agent_conflict:
            agent_ev = (
                "no_match_in_title_desc_ocr; vision_api_key_not_configured"
                if not vision_available
                else "no_match_in_title_desc_ocr_or_vision"
            )
        if vmap == "unknown" and not map_conflict:
            map_ev = (
                "no_match_in_title_desc_ocr; vision_api_key_not_configured"
                if not vision_available
                else "no_match_in_title_desc_ocr_or_vision"
            )
        if player == "unknown" and not player_conflict:
            player_ev = "no_player_match_in_title_desc_ocr"

        patch, patch_conf, patch_ev = infer_patch(v.get("published_at", ""), patch_table)

        confidence_obj = {
            "agent": agent_conf,
            "map": map_conf,
            "player": player_conf,
            "patch": patch_conf,
            "rank_tier": "channel_level",
        }
        evidence_obj: dict[str, Any] = {
            "agent": agent_ev,
            "map": map_ev,
            "player": player_ev,
            "patch": patch_ev,
            "rank_tier": f"channel_attribute:{v.get('channel_rank_tier', 'Immortal+')}",
            "ocr_excerpt": ocr_text[:200] if ocr_text else "",
            "stages": {
                "agent": agent_stage,
                "map": map_stage,
                "player": player_stage,
            },
        }
        conflicts: dict[str, Any] = {}
        if agent_conflict:
            conflicts["agent"] = agent_conflict
        if map_conflict:
            conflicts["map"] = map_conflict
        if player_conflict:
            conflicts["player"] = player_conflict
        if conflicts:
            evidence_obj["conflicts"] = conflicts

        if v.get("split_evidence"):
            evidence_obj["split_evidence"] = v["split_evidence"]
        if v.get("multi_match_note"):
            evidence_obj["multi_match_note"] = v["multi_match_note"]

        chapters_json_str = (
            chapters_raw
            if isinstance(chapters_raw, str)
            else json.dumps(chapters_raw, ensure_ascii=False)
        )

        record = {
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
            "description": description,
            "chapters_json": chapters_json_str,
            "confidence_json": json.dumps(confidence_obj, ensure_ascii=False),
            "source_evidence": json.dumps(evidence_obj, ensure_ascii=False),
        }
        if v["video_id"] in corrections:
            record = apply_corrections_to_record(record, corrections[v["video_id"]])

        missing_fields = [
            f
            for f in ("agent", "map", "player")
            if record[f] == "unknown"
        ]
        if missing_fields:
            pending_vision.append(
                {
                    "video_id": v["video_id"],
                    "title": title,
                    "channel": v.get("channel", ""),
                    "thumbnail_path": thumb_path,
                    "thumbnail_url": v.get("thumbnail_url"),
                    "missing_fields": missing_fields,
                }
            )

        enriched.append(record)

    if pending_vision_path is not None:
        pending_vision_path.write_text(
            json.dumps(pending_vision, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    return enriched


def _existing_thumb_path(video_id: str, thumb_dir: Path) -> str | None:
    """Locate an existing downloaded thumbnail for video_id."""
    base_id = video_id.split("#")[0]
    for ext in (".jpg", ".webp", ".png"):
        cand = thumb_dir / f"{base_id}{ext}"
        if cand.exists() and cand.stat().st_size > 0:
            return str(cand)
    return None


def apply_stage1_to_db(
    db_path: Path,
    raw_cache_path: Path,
    player_handles_path: Path,
    pending_vision_path: Path,
    thumbs_dir: Path = Path("thumbnails"),
    storyboards_dir: Path = Path("storyboards"),
) -> dict[str, Any]:
    """Run Stage 1 text expansion, fusion, and asset preparation on existing vod.db."""
    import sqlite3
    from valorant_vod_db.collector import download_thumbnail
    from valorant_vod_db.db import init_db, upsert_videos
    from valorant_vod_db.storyboard import prepare_storyboard_frames

    init_db(db_path)
    raw_cache: dict[str, Any] = (
        json.loads(raw_cache_path.read_text(encoding="utf-8"))
        if raw_cache_path.exists()
        else {}
    )

    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        db_rows = [dict(r) for r in conn.execute("SELECT * FROM videos").fetchall()]

    for r in db_rows:
        bid = r["video_id"].split("#")[0]
        meta = raw_cache.get(bid, {})
        if not r.get("description"):
            r["description"] = meta.get("description") or ""
        if not r.get("chapters_json") or r["chapters_json"] == "[]":
            r["chapters_json"] = json.dumps(meta.get("chapters") or [], ensure_ascii=False)

    # 1. Auto-generate player_handles.yaml from title-identified DB rows
    handles_map = build_player_handles_dict(db_rows)
    save_player_handles(handles_map, player_handles_path)

    # 2. Learn unique per-channel title templates
    channel_templates = learn_channel_title_templates(db_rows)
    corrections = load_corrections(resolve_corrections_path(db_path))

    updated_rows: list[dict[str, Any]] = []
    pending_vision: list[dict[str, Any]] = []
    player_stage1_breakdown: Counter[str] = Counter()
    storyboard_ok_count = 0
    storyboard_fail_count = 0

    for r in db_rows:
        vid = r["video_id"]
        bid = vid.split("#")[0]
        title = r["title"]
        ch = r["channel"]
        desc = r.get("description") or ""
        chapters_text = chapters_to_text(r.get("chapters_json"))
        conf = json.loads(r["confidence_json"])
        ev = json.loads(r["source_evidence"])
        prev_stages = ev.get("stages") or {}
        admin_locked_fields = set(corrections.get(vid, {}).get("fields", {}).keys())
        for f in ("agent", "map", "player"):
            if prev_stages.get(f) == "admin" or "admin_correction:" in str(ev.get(f, "")):
                admin_locked_fields.add(f)

        # Baseline candidates from current DB state
        base_cands: dict[str, list[dict[str, str]]] = {}
        for f in ("agent", "map", "player"):
            c_list: list[dict[str, str]] = []
            if r[f] and r[f] != "unknown":
                c_list.append(
                    {
                        "value": r[f],
                        "confidence": conf.get(f, "medium"),
                        "evidence": str(ev.get(f, "baseline")),
                        "stage": prev_stages.get(f, "baseline"),
                    }
                )
            base_cands[f] = c_list

        # Stage 1 dictionary expansion across description & chapters
        for f, aliases in (("agent", AGENT_ALIASES), ("map", MAP_ALIASES), ("player", PLAYER_ALIASES)):
            if f in admin_locked_fields:
                continue
            if desc:
                if f == "player":
                    val, alias = match_player_aliases_text(desc)
                else:
                    val, alias = match_dictionary(desc, aliases)
                if val:
                    base_cands[f].append(
                        {
                            "value": val,
                            "confidence": "medium",
                            "evidence": f"stage1:description_match:{alias}",
                            "stage": "stage1",
                        }
                    )
            if chapters_text:
                if f == "player":
                    val, alias = match_player_aliases_text(chapters_text)
                else:
                    val, alias = match_dictionary(chapters_text, aliases)
                if val:
                    base_cands[f].append(
                        {
                            "value": val,
                            "confidence": "medium",
                            "evidence": f"stage1:chapters_match:{alias}",
                            "stage": "stage1",
                        }
                    )

        # Stage 1 player handle & title template
        if "player" not in admin_locked_fields:
            h_player, h_key = match_player_handle(desc, handles_map)
            if h_player:
                base_cands["player"].append(
                    {
                        "value": h_player,
                        "confidence": "medium",
                        "evidence": f"stage1:description_handle:{h_key}",
                        "stage": "stage1",
                    }
                )
            if ch in channel_templates:
                t_player = apply_title_template(
                    strip_guest_player_clauses(title), channel_templates[ch]
                )
                if t_player:
                    base_cands["player"].append(
                        {
                            "value": t_player,
                            "confidence": "medium",
                            "evidence": f"stage1:title_template:{ch}",
                            "stage": "stage1",
                        }
                    )

        # Fuse per field
        new_vals: dict[str, str] = {}
        new_confs: dict[str, str] = dict(conf)
        new_ev: dict[str, Any] = dict(ev)
        new_stages: dict[str, str] = {}
        conflicts: dict[str, Any] = dict(ev.get("conflicts") or {})

        for f in ("agent", "map", "player"):
            if f in admin_locked_fields:
                new_vals[f] = r[f]
                new_confs[f] = conf.get(f, "high" if r[f] != "unknown" else "none")
                new_stages[f] = prev_stages.get(f, "admin")
                conflicts.pop(f, None)
                continue
            val, c_lvl, c_ev, c_stage, c_conf = fuse_field_candidates(base_cands[f])
            new_vals[f] = val
            new_confs[f] = c_lvl
            new_stages[f] = c_stage
            if c_conf:
                conflicts[f] = c_conf
                new_ev[f] = c_ev
            elif val != "unknown":
                new_ev[f] = c_ev
            # Track Stage 1 player breakdown for newly identified players
            if f == "player" and r["player"] == "unknown" and val != "unknown" and c_stage == "stage1":
                if "description_handle:" in c_ev:
                    player_stage1_breakdown["description_handle"] += 1
                elif "title_template:" in c_ev:
                    player_stage1_breakdown["title_template"] += 1
                elif "chapters_match:" in c_ev:
                    player_stage1_breakdown["chapters_match"] += 1
                else:
                    player_stage1_breakdown["description_match"] += 1

        new_ev["stages"] = new_stages
        if conflicts:
            new_ev["conflicts"] = conflicts

        missing_fields = [
            f for f in ("agent", "map", "player") if new_vals[f] == "unknown"
        ]
        if missing_fields:
            thumb_path = _existing_thumb_path(vid, thumbs_dir)
            if not thumb_path and r.get("thumbnail_url"):
                dl = download_thumbnail(bid, r["thumbnail_url"], thumbs_dir)
                thumb_path = str(dl) if dl else None

            cached_sbs = raw_cache.get(bid, {}).get("storyboards")
            sb_frames, sb_status = prepare_storyboard_frames(
                vid, storyboards_dir, cached_storyboards=cached_sbs, num_frames=4
            )
            if sb_frames:
                storyboard_ok_count += 1
            else:
                storyboard_fail_count += 1
                new_ev["storyboard_status"] = sb_status

            pending_vision.append(
                {
                    "video_id": vid,
                    "title": title,
                    "channel": ch,
                    "thumbnail_path": thumb_path,
                    "thumbnail_url": r.get("thumbnail_url"),
                    "storyboard_frames": sb_frames,
                    "storyboard_status": sb_status,
                    "missing_fields": missing_fields,
                }
            )

        updated_rows.append(
            {
                **r,
                "agent": new_vals["agent"],
                "map": new_vals["map"],
                "player": new_vals["player"],
                "confidence_json": json.dumps(new_confs, ensure_ascii=False),
                "source_evidence": json.dumps(new_ev, ensure_ascii=False),
            }
        )

    upsert_videos(db_path, updated_rows)
    pending_vision_path.write_text(
        json.dumps(pending_vision, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    return {
        "total_videos": len(updated_rows),
        "handles_learned": len(handles_map),
        "templates_learned": len(channel_templates),
        "channel_templates": channel_templates,
        "player_stage1_breakdown": dict(player_stage1_breakdown),
        "pending_count": len(pending_vision),
        "storyboard_ok": storyboard_ok_count,
        "storyboard_fail": storyboard_fail_count,
    }


def apply_vision_stages_to_db(
    db_path: Path,
    stage2_results: dict[str, dict[str, dict[str, str]]],
    stage3_results: dict[str, dict[str, dict[str, str]]] | None = None,
) -> dict[str, Any]:
    """Fuse Stage 2 (thumbnail) and Stage 3 (storyboard) Vision observations into vod.db."""
    import sqlite3
    from valorant_vod_db.db import init_db, upsert_videos

    init_db(db_path)
    stage3_results = stage3_results or {}
    corrections = load_corrections(resolve_corrections_path(db_path))

    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        db_rows = [dict(r) for r in conn.execute("SELECT * FROM videos").fetchall()]

    updated_rows: list[dict[str, Any]] = []
    stage2_added: Counter[str] = Counter()
    stage3_added: Counter[str] = Counter()
    resolved_conflicts = 0

    for r in db_rows:
        vid = r["video_id"]
        s2_obs = stage2_results.get(vid, {})
        s3_obs = stage3_results.get(vid, {})
        if not s2_obs and not s3_obs:
            continue

        conf = json.loads(r["confidence_json"])
        ev = json.loads(r["source_evidence"])
        prev_stages = dict(ev.get("stages") or {})
        conflicts: dict[str, Any] = dict(ev.get("conflicts") or {})
        admin_locked_fields = set(corrections.get(vid, {}).get("fields", {}).keys())
        for f in ("agent", "map", "player"):
            if prev_stages.get(f) == "admin" or "admin_correction:" in str(ev.get(f, "")):
                admin_locked_fields.add(f)

        new_vals: dict[str, str] = {}
        new_confs: dict[str, str] = dict(conf)
        new_ev: dict[str, Any] = dict(ev)
        new_stages: dict[str, str] = dict(prev_stages)

        for f in ("agent", "map", "player"):
            if f in admin_locked_fields:
                new_vals[f] = r[f]
                new_confs[f] = conf.get(f, "high" if r[f] != "unknown" else "none")
                new_stages[f] = prev_stages.get(f, "admin")
                conflicts.pop(f, None)
                continue
            cands: list[dict[str, str]] = []
            if r[f] and r[f] != "unknown":
                cands.append(
                    {
                        "value": r[f],
                        "confidence": conf.get(f, "medium"),
                        "evidence": str(ev.get(f, "baseline")),
                        "stage": prev_stages.get(f, "baseline"),
                    }
                )
            elif f in conflicts and isinstance(conflicts[f], dict):
                for cc in conflicts[f].get("candidates", []):
                    cands.append(cc)

            if f in s2_obs:
                obs2 = s2_obs[f]
                if obs2.get("value") and obs2["value"] != "unknown":
                    cands.append(
                        {
                            "value": obs2["value"],
                            "confidence": obs2.get("confidence", "high"),
                            "evidence": obs2.get("evidence", "stage2:vision"),
                            "stage": "stage2",
                        }
                    )
                else:
                    new_ev.setdefault("vision_notes", {})[f"stage2_{f}"] = obs2.get(
                        "evidence", "stage2:unknown"
                    )

            if f in s3_obs:
                obs3 = s3_obs[f]
                if obs3.get("value") and obs3["value"] != "unknown":
                    cands.append(
                        {
                            "value": obs3["value"],
                            "confidence": obs3.get("confidence", "high"),
                            "evidence": obs3.get("evidence", "stage3:vision"),
                            "stage": "stage3",
                        }
                    )
                else:
                    new_ev.setdefault("vision_notes", {})[f"stage3_{f}"] = obs3.get(
                        "evidence", "stage3:unknown"
                    )

            val, c_lvl, c_ev, c_stage, c_conf = fuse_field_candidates(cands)
            new_vals[f] = val
            new_confs[f] = c_lvl
            new_stages[f] = c_stage
            if c_conf:
                conflicts[f] = c_conf
                new_ev[f] = c_ev
            else:
                if f in conflicts and val != "unknown":
                    conflicts.pop(f, None)
                    resolved_conflicts += 1
                if val != "unknown":
                    new_ev[f] = c_ev

            if r[f] == "unknown" and val != "unknown":
                if c_stage == "stage2":
                    stage2_added[f] += 1
                elif c_stage == "stage3":
                    stage3_added[f] += 1

        new_ev["stages"] = new_stages
        if conflicts:
            new_ev["conflicts"] = conflicts
        else:
            new_ev.pop("conflicts", None)

        updated_rows.append(
            {
                **r,
                "agent": new_vals["agent"],
                "map": new_vals["map"],
                "player": new_vals["player"],
                "confidence_json": json.dumps(new_confs, ensure_ascii=False),
                "source_evidence": json.dumps(new_ev, ensure_ascii=False),
            }
        )

    upsert_videos(db_path, updated_rows)
    return {
        "updated_rows": len(updated_rows),
        "stage2_added": dict(stage2_added),
        "stage3_added": dict(stage3_added),
        "resolved_conflicts": resolved_conflicts,
    }


def apply_v14_players_to_db(
    db_path: Path,
    raw_cache_path: Path = Path("raw_videos.json"),
    players_path: Path = Path("players.yaml"),
    teams_path: Path = Path("teams.yaml"),
    dry_run: bool = False,
    corrections_path: Path | None = None,
) -> dict[str, Any]:
    """Re-identify players across all DB videos using v1.4 players.yaml & teams.yaml rules."""
    import sqlite3
    from valorant_vod_db.db import init_db, upsert_videos

    init_db(db_path)
    corr_path = resolve_corrections_path(db_path, corrections_path)
    corrections = load_corrections(corr_path)
    player_lookup = load_players_dictionary(players_path)["lookup"]
    team_lookup = load_teams_dictionary(teams_path)["lookup"]
    raw_cache: dict[str, Any] = (
        json.loads(raw_cache_path.read_text(encoding="utf-8"))
        if raw_cache_path.exists()
        else {}
    )

    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        db_rows = [dict(r) for r in conn.execute("SELECT * FROM videos").fetchall()]

    for r in db_rows:
        bid = r["video_id"].split("#")[0]
        meta = raw_cache.get(bid, {})
        if not r.get("description"):
            r["description"] = meta.get("description") or ""

    before_identified = sum(1 for r in db_rows if r["player"] != "unknown")
    newly_identified: list[dict[str, Any]] = []
    still_unknown: list[dict[str, Any]] = []
    overwrites: list[dict[str, Any]] = []
    conflicts: list[dict[str, Any]] = []
    updated_rows: list[dict[str, Any]] = []

    for r in db_rows:
        vid = r["video_id"]
        title = r["title"] or ""
        desc = r.get("description") or ""
        old_player = r["player"]
        conf = json.loads(r["confidence_json"])
        ev = json.loads(r["source_evidence"])
        old_conf = conf.get("player", "none")
        old_ev = str(ev.get("player", ""))
        prev_stages = dict(ev.get("stages") or {})
        old_stage = prev_stages.get("player", "baseline")

        # Protect admin corrections, channel_fixed_player, and Stage 2 Vision-confirmed players
        is_admin_locked = (
            old_stage == "admin"
            or "admin_correction:" in old_ev
            or "player" in corrections.get(vid, {}).get("fields", {})
        )
        is_protected = is_admin_locked or (
            old_player != "unknown"
            and (old_stage == "stage2" or "channel_fixed_player:" in old_ev)
        )

        title_cands = match_player_v14_text(title, player_lookup, team_lookup, source="title")
        desc_cands = (
            match_player_v14_text(desc, player_lookup, team_lookup, source="description")
            if not title_cands and desc
            else []
        )
        cands = title_cands or desc_cands

        new_player = old_player
        new_conf = old_conf
        new_ev_str = old_ev
        new_stage = old_stage
        ev_conflicts = dict(ev.get("conflicts") or {})

        if is_admin_locked:
            continue

        if old_player == "unknown":
            if not cands:
                still_unknown.append(
                    {
                        "video_id": vid,
                        "title": title,
                        "channel": r.get("channel", ""),
                        "reason": "no_match_in_players_yaml",
                    }
                )
            else:
                distinct = {c["value"].lower() for c in cands}
                # If multiple distinct candidates in description (medium) or solo title, conflict
                if len(distinct) > 1 and cands[0].get("pattern") not in ("pattern1", "pattern2"):
                    conflict_entry = {
                        "video_id": vid,
                        "title": title,
                        "existing_player": old_player,
                        "existing_conf": old_conf,
                        "existing_evidence": old_ev,
                        "v14_candidates": cands,
                    }
                    conflicts.append(conflict_entry)
                    ev_conflicts["player"] = {"candidates": cands}
                    still_unknown.append(
                        {
                            "video_id": vid,
                            "title": title,
                            "channel": r.get("channel", ""),
                            "reason": "ambiguous_multiple_candidates",
                        }
                    )
                else:
                    winner = cands[0]
                    new_player = winner["value"]
                    new_conf = winner["confidence"]
                    new_ev_str = winner["evidence"]
                    new_stage = "stage1"
                    newly_identified.append(
                        {
                            "video_id": vid,
                            "title": title,
                            "channel": r.get("channel", ""),
                            "player": new_player,
                            "confidence": new_conf,
                            "evidence": new_ev_str,
                            "pattern": winner.get("pattern", ""),
                        }
                    )
        elif not is_protected and cands:
            winner = cands[0]
            if winner["value"].lower() != old_player.lower() and winner["confidence"] == "high":
                is_canonical_equiv = (
                    (old_player.lower(), winner["value"].lower())
                    in {("cryo", "cryocells"), ("ion", "ion2x")}
                )
                if (
                    old_conf != "high"
                    or winner.get("pattern") in ("pattern1", "pattern2")
                    or is_canonical_equiv
                ):
                    overwrites.append(
                        {
                            "video_id": vid,
                            "title": title,
                            "old_player": old_player,
                            "old_conf": old_conf,
                            "old_evidence": old_ev,
                            "new_player": winner["value"],
                            "new_conf": winner["confidence"],
                            "new_evidence": winner["evidence"],
                        }
                    )
                    new_player = winner["value"]
                    new_conf = winner["confidence"]
                    new_ev_str = winner["evidence"]
                    new_stage = "stage1"
                else:
                    # High vs high solo disagreement (e.g. duo title) -> keep existing and record conflict
                    conflict_entry = {
                        "video_id": vid,
                        "title": title,
                        "existing_player": old_player,
                        "existing_conf": old_conf,
                        "existing_evidence": old_ev,
                        "v14_candidates": cands,
                    }
                    conflicts.append(conflict_entry)
                    ev_conflicts["player"] = {
                        "existing": {
                            "value": old_player,
                            "confidence": old_conf,
                            "evidence": old_ev,
                        },
                        "candidates": cands,
                    }

        if new_player != old_player or "player" in ev_conflicts:
            new_confs = dict(conf)
            new_confs["player"] = new_conf
            new_ev = dict(ev)
            new_ev["player"] = new_ev_str
            prev_stages["player"] = new_stage
            new_ev["stages"] = prev_stages
            if ev_conflicts:
                new_ev["conflicts"] = ev_conflicts
            updated_rows.append(
                {
                    **r,
                    "player": new_player,
                    "confidence_json": json.dumps(new_confs, ensure_ascii=False),
                    "source_evidence": json.dumps(new_ev, ensure_ascii=False),
                }
            )

    if not dry_run and updated_rows:
        upsert_videos(db_path, updated_rows, corrections_path=corr_path)

    total = len(db_rows)
    after_identified = before_identified + len(newly_identified)
    return {
        "total_videos": total,
        "before_identified": before_identified,
        "before_rate_pct": round(before_identified / total * 100, 1) if total else 0.0,
        "after_identified": after_identified,
        "after_rate_pct": round(after_identified / total * 100, 1) if total else 0.0,
        "newly_identified": newly_identified,
        "still_unknown": still_unknown,
        "overwrites": overwrites,
        "conflicts": conflicts,
        "updated_rows_count": len(updated_rows),
    }


_FT_AUDIT_MARKER_RE = re.compile(
    r"(?i)(?:(?<![a-z0-9])(?:ft|feat|featuring)\.?(?![a-z0-9])|(?<![a-z0-9])w/)"
)


def _player_appears_in_text(player: str, text: str) -> bool:
    if not player or player == "unknown" or not text:
        return False
    aliases = [player, *PLAYER_ALIASES.get(player, [])]
    for a in dict.fromkeys(aliases):
        if _alias_matches(text, a):
            return True
    return False


def audit_ft_player_misidentifications(
    db_path: Path,
    players_path: Path = Path("players.yaml"),
    teams_path: Path = Path("teams.yaml"),
) -> dict[str, Any]:
    """Scan vod.db for rows whose player label likely came from a guest (ft./w//with) clause."""
    import sqlite3

    player_lookup = load_players_dictionary(players_path)["lookup"]
    team_lookup = load_teams_dictionary(teams_path)["lookup"]

    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        rows = [dict(r) for r in conn.execute("SELECT * FROM videos").fetchall()]

    guest_title_rows: list[dict[str, Any]] = []
    suspects: list[dict[str, Any]] = []
    confirmed_fixes: list[dict[str, Any]] = []
    review_pending: list[dict[str, Any]] = []

    for r in rows:
        title = r.get("title") or ""
        stripped_title = strip_guest_player_clauses(title, player_lookup, team_lookup)
        has_marker = bool(_FT_AUDIT_MARKER_RE.search(title))
        has_guest_change = stripped_title != re.sub(r"  +", " ", title)
        if not has_marker and not has_guest_change:
            continue

        guest_title_rows.append(r)
        cur_player = r.get("player") or "unknown"
        if cur_player == "unknown":
            continue

        # Check if current player appears in original title (or aliases) AND disappears after stripping guest clauses
        in_raw = _player_appears_in_text(cur_player, title)
        in_stripped = _player_appears_in_text(cur_player, stripped_title)
        if not in_raw or in_stripped:
            continue

        v14_cands = match_player_v14_text(title, player_lookup, team_lookup, source="title")
        alias_val, alias_tok = match_player_aliases_text(
            stripped_title, player_lookup, team_lookup, strip_guests=False
        )
        new_player = v14_cands[0]["value"] if v14_cands else (alias_val or "unknown")
        new_ev = v14_cands[0]["evidence"] if v14_cands else (f"title_match:{alias_tok}" if alias_val else "")

        desc = r.get("description") or ""
        stripped_desc = strip_guest_player_clauses(desc, player_lookup, team_lookup)
        desc_confirms_new = _player_appears_in_text(new_player, stripped_desc) if new_player != "unknown" else False

        entry = {
            "video_id": r["video_id"],
            "title": title,
            "stripped_title": stripped_title.strip(),
            "old_player": cur_player,
            "new_player": new_player,
            "new_evidence": new_ev,
            "desc_confirms_new": desc_confirms_new,
        }
        suspects.append(entry)

        if (
            new_player != "unknown"
            and new_player.lower() != cur_player.lower()
            and (v14_cands or alias_val)
        ):
            confirmed_fixes.append(
                {
                    **entry,
                    "reason": (
                        f"current player '{cur_player}' only in guest clause; "
                        f"POV player in title is '{new_player}' ({new_ev})"
                        + (" + description corroborated" if desc_confirms_new else "")
                    ),
                }
            )
        else:
            review_pending.append(
                {
                    **entry,
                    "reason": "no_unambiguous_pov_player_after_stripping_guest_clause",
                }
            )

    return {
        "total_videos": len(rows),
        "guest_clause_titles_count": len(guest_title_rows),
        "suspect_ft_derived_count": len(suspects),
        "confirmed_fixes_count": len(confirmed_fixes),
        "review_pending_count": len(review_pending),
        "confirmed_fixes": confirmed_fixes,
        "review_pending": review_pending,
    }


def apply_ft_player_fixes(
    db_path: Path,
    fixes: list[dict[str, Any]],
    corrections_path: Path | None = None,
) -> int:
    """Apply confirmed ft-clause player corrections to vod.db, respecting admin corrections."""
    import sqlite3
    from datetime import datetime, timedelta, timezone

    if not fixes or not db_path.exists():
        return 0

    jst = timezone(timedelta(hours=9))
    now_iso = datetime.now(jst).isoformat(timespec="seconds")
    corrections = load_corrections(resolve_corrections_path(db_path, corrections_path))
    updated = 0

    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        for fix in fixes:
            vid = fix["video_id"]
            if "player" in corrections.get(vid, {}).get("fields", {}):
                continue
            row = conn.execute(
                "SELECT player, confidence_json, source_evidence FROM videos WHERE video_id = ?",
                (vid,),
            ).fetchone()
            if row is None:
                continue

            old_player = row["player"]
            try:
                conf = json.loads(row["confidence_json"] or "{}")
            except json.JSONDecodeError:
                conf = {}
            try:
                ev = json.loads(row["source_evidence"] or "{}")
            except json.JSONDecodeError:
                ev = {}

            if (ev.get("stages") or {}).get("player") == "admin" or "admin_correction:" in str(
                ev.get("player") or ""
            ):
                continue

            new_player = fix["new_player"]
            conf["player"] = "high"
            ev.setdefault("player_before_v2_7_ft_fix", ev.get("player"))
            ev["player"] = f"ft_fix_v2_7:{old_player}->{new_player} ({fix.get('new_evidence', '')})"
            stages = ev.setdefault("stages", {})
            if isinstance(stages, dict):
                stages["player"] = "stage1"
            if isinstance(ev.get("conflicts"), dict):
                ev["conflicts"].pop("player", None)
                if not ev["conflicts"]:
                    ev.pop("conflicts", None)
            ev["ft_fix_v2_7"] = {
                "old_player": old_player,
                "new_player": new_player,
                "reason": fix.get("reason", ""),
                "fixed_at": now_iso,
            }

            conn.execute(
                "UPDATE videos SET player = ?, confidence_json = ?, source_evidence = ? WHERE video_id = ?",
                (
                    new_player,
                    json.dumps(conf, ensure_ascii=False),
                    json.dumps(ev, ensure_ascii=False),
                    vid,
                ),
            )
            updated += 1
        conn.commit()
    return updated

