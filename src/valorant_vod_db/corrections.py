"""Admin manual corrections loader, validator, and highest-priority applicator."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import yaml

from valorant_vod_db.dictionaries import AGENT_ALIASES, MAP_ALIASES, strip_accents

JST = timezone(timedelta(hours=9))

CORRECTION_FIELDS: tuple[str, ...] = ("map", "agent", "player", "patch")
CORRECTION_META_KEYS: tuple[str, ...] = ("note", "reason", "updated_at", "by")

_CORRECTIONS_HEADER = """\
# Valorant ランクVOD検索DB — 管理者手動修正 (Admin Corrections)
#
# 日次更新 (update.py) や再特定 (identify / stage1 / stage2 / v1.4) で上書きされず、
# 公開JSON生成 (vod-db export-site) および DB 適用時に最優先で反映されます。
#
# 書き方（動画IDと正しい値を1行書くだけ）:
#   <video_id>: { map: Bind }
#   <video_id>: { map: Haven, agent: Jett, player: TenZ }
#   <video_id>: { map: Sunset, note: "2026-12-07 目視確認" }
#
# 対象フィールド: map, agent, player, patch（省略したフィールドは自動判定値を維持）
# 動画IDは YouTube URL の `v=` 後ろの11文字（複数試合分割動画は `xxxxxxxxxxx#m1`）。
# 修正後は `vod-db export-site`（または次回の `python update.py`）で公開JSONに反映されます。
"""


def resolve_corrections_path(db_path: Path, corrections_path: Path | None = None) -> Path:
    """Resolve corrections.yaml path (explicit path, or sibling of db_path)."""
    if corrections_path is not None:
        return corrections_path
    return Path(db_path).parent / "corrections.yaml"


def _build_alias_lookup(aliases_map: dict[str, list[str]], fold_accents: bool = False) -> dict[str, str]:
    lookup: dict[str, str] = {}
    for canonical, aliases in aliases_map.items():
        keys = [canonical, *aliases]
        for k in keys:
            norm = k.strip().lower()
            if fold_accents:
                norm = strip_accents(norm)
            lookup[norm] = canonical
    return lookup


_MAP_LOOKUP = _build_alias_lookup(MAP_ALIASES, fold_accents=True)
_AGENT_LOOKUP = _build_alias_lookup(AGENT_ALIASES, fold_accents=True)


def _canonicalize_field_value(field: str, raw_val: Any) -> str:
    """Validate and canonicalize a single correction field value."""
    if raw_val is None:
        raise ValueError(f"Correction value for '{field}' cannot be empty/null.")
    val = str(raw_val).strip()
    if not val:
        raise ValueError(f"Correction value for '{field}' cannot be empty.")
    if val.lower() == "unknown":
        return "unknown"

    if field == "map":
        key = strip_accents(val).lower()
        if key not in _MAP_LOOKUP:
            valid = ", ".join(MAP_ALIASES.keys())
            raise ValueError(f"Unknown map '{val}'. Valid maps: {valid}, unknown")
        return _MAP_LOOKUP[key]

    if field == "agent":
        key = strip_accents(val).lower()
        if key not in _AGENT_LOOKUP:
            valid = ", ".join(AGENT_ALIASES.keys())
            raise ValueError(f"Unknown agent '{val}'. Valid agents: {valid}, unknown")
        return _AGENT_LOOKUP[key]

    return val


def load_corrections(path: Path) -> dict[str, dict[str, Any]]:
    """Load and validate admin corrections from corrections.yaml."""
    if not path.exists():
        return {}
    raw_text = path.read_text(encoding="utf-8")
    if not raw_text.strip():
        return {}
    data = yaml.safe_load(raw_text)
    if not data:
        return {}
    if not isinstance(data, dict):
        raise ValueError(f"Invalid corrections file format in {path}: expected mapping.")

    entries = data.get("corrections")
    if not entries:
        return {}
    if not isinstance(entries, dict):
        raise ValueError(f"Invalid 'corrections' section in {path}: expected mapping.")

    allowed_keys = set(CORRECTION_FIELDS) | set(CORRECTION_META_KEYS)
    normalized: dict[str, dict[str, Any]] = {}
    for raw_vid, entry in entries.items():
        vid = str(raw_vid).strip()
        if not vid:
            raise ValueError("Corrections entry has an empty video_id.")
        if not isinstance(entry, dict):
            raise ValueError(f"Correction for '{vid}' must be a mapping (e.g. {{ map: Bind }}).")

        unknown_keys = set(entry.keys()) - allowed_keys
        if unknown_keys:
            raise ValueError(
                f"Unknown keys {sorted(unknown_keys)} in correction for '{vid}'. "
                f"Allowed: {sorted(allowed_keys)}"
            )

        fields: dict[str, str] = {}
        for f in CORRECTION_FIELDS:
            if f in entry:
                fields[f] = _canonicalize_field_value(f, entry[f])

        if not fields:
            raise ValueError(
                f"Correction for '{vid}' must specify at least one of {CORRECTION_FIELDS}."
            )

        meta: dict[str, Any] = {}
        for mk in CORRECTION_META_KEYS:
            if mk in entry and entry[mk] is not None:
                meta[mk] = str(entry[mk]).strip()

        normalized[vid] = {"fields": fields, "meta": meta}

    return normalized


def apply_corrections_to_record(
    record: dict[str, Any], correction: dict[str, Any]
) -> dict[str, Any]:
    """Apply an admin correction entry onto a single video record dict with highest priority."""
    out = dict(record)
    fields: dict[str, str] = correction.get("fields", {})
    meta: dict[str, Any] = correction.get("meta", {})
    note = meta.get("note") or meta.get("reason") or ""

    has_conf = "confidence_json" in out
    has_ev = "source_evidence" in out

    conf: dict[str, Any] = {}
    if has_conf:
        raw_conf = out.get("confidence_json")
        if isinstance(raw_conf, dict):
            conf = dict(raw_conf)
        elif isinstance(raw_conf, str) and raw_conf.strip():
            try:
                conf = json.loads(raw_conf)
            except json.JSONDecodeError:
                conf = {}

    ev: dict[str, Any] = {}
    if has_ev:
        raw_ev = out.get("source_evidence")
        if isinstance(raw_ev, dict):
            ev = dict(raw_ev)
        elif isinstance(raw_ev, str) and raw_ev.strip():
            try:
                parsed = json.loads(raw_ev)
                if isinstance(parsed, dict):
                    ev = parsed
            except json.JSONDecodeError:
                ev = {}

    for field, val in fields.items():
        prev_val = out.get(field)
        if has_ev and prev_val is not None and prev_val != val:
            ev.setdefault("before_admin_correction", {})
            if isinstance(ev["before_admin_correction"], dict):
                ev["before_admin_correction"].setdefault(field, prev_val)

        out[field] = val
        if has_conf:
            conf[field] = "high" if val != "unknown" else "none"
        if has_ev:
            ev[field] = f"admin_correction:{val}" + (f" ({note})" if note else "")
            stages = ev.setdefault("stages", {})
            if isinstance(stages, dict):
                stages[field] = "admin"
            admin_meta = ev.setdefault("admin_corrections", {})
            if isinstance(admin_meta, dict):
                admin_meta[field] = {"value": val, **meta}
            conflicts = ev.get("conflicts")
            if isinstance(conflicts, dict) and field in conflicts:
                conflicts.pop(field, None)
                if not conflicts:
                    ev.pop("conflicts", None)

    if has_conf:
        out["confidence_json"] = json.dumps(conf, ensure_ascii=False)
    if has_ev:
        out["source_evidence"] = json.dumps(ev, ensure_ascii=False)

    return out


def apply_corrections_to_records(
    records: list[dict[str, Any]], corrections: dict[str, dict[str, Any]]
) -> list[dict[str, Any]]:
    """Apply loaded admin corrections to a list of video record dicts."""
    if not corrections:
        return records
    result: list[dict[str, Any]] = []
    for rec in records:
        vid = rec.get("video_id")
        corr = corrections.get(vid) if vid else None
        result.append(apply_corrections_to_record(rec, corr) if corr else rec)
    return result


def apply_corrections_to_db(
    db_path: Path, corrections_path: Path | None = None
) -> dict[str, Any]:
    """Apply corrections.yaml directly to matching rows in SQLite vod.db."""
    path = resolve_corrections_path(db_path, corrections_path)
    corrections = load_corrections(path)
    if not corrections or not db_path.exists():
        return {
            "loaded": len(corrections),
            "applied_rows": 0,
            "missing_video_ids": sorted(corrections.keys()) if corrections else [],
        }

    applied_rows = 0
    missing: list[str] = []
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        for vid, corr in corrections.items():
            row = conn.execute(
                "SELECT video_id, map, agent, player, patch, confidence_json, source_evidence "
                "FROM videos WHERE video_id = ?",
                (vid,),
            ).fetchone()
            if row is None:
                missing.append(vid)
                continue
            updated = apply_corrections_to_record(dict(row), corr)
            conn.execute(
                "UPDATE videos SET map = ?, agent = ?, player = ?, patch = ?, "
                "confidence_json = ?, source_evidence = ? WHERE video_id = ?",
                (
                    updated["map"],
                    updated["agent"],
                    updated["player"],
                    updated["patch"],
                    updated["confidence_json"],
                    updated["source_evidence"],
                    vid,
                ),
            )
            applied_rows += 1
        conn.commit()

    return {
        "loaded": len(corrections),
        "applied_rows": applied_rows,
        "missing_video_ids": missing,
    }


def _format_flow_entry(vid: str, entry: dict[str, Any]) -> str:
    parts: list[str] = []
    for key in (*CORRECTION_FIELDS, *CORRECTION_META_KEYS):
        if key in entry and entry[key] is not None:
            dumped = yaml.safe_dump(
                {key: entry[key]}, allow_unicode=True, default_flow_style=True, width=1000
            ).strip()
            # yaml.safe_dump({k: v}, default_flow_style=True) -> "{k: v}"
            inner = dumped[1:-1].strip()
            parts.append(inner)
    key_str = yaml.safe_dump(vid, allow_unicode=True).splitlines()[0]
    if key_str.endswith("..."):
        key_str = key_str[:-3].strip()
    return f"  {key_str}: {{ {', '.join(parts)} }}"


def upsert_correction_entry(
    path: Path,
    video_id: str,
    updates: dict[str, str],
    note: str | None = None,
    by: str = "admin",
) -> dict[str, Any]:
    """Add or update a single video_id entry in corrections.yaml using compact 1-line syntax."""
    vid = str(video_id).strip()
    if not vid:
        raise ValueError("video_id cannot be empty.")

    validated_updates: dict[str, str] = {}
    for k, v in updates.items():
        if k not in CORRECTION_FIELDS:
            raise ValueError(f"Unsupported correction field '{k}'. Allowed: {CORRECTION_FIELDS}")
        validated_updates[k] = _canonicalize_field_value(k, v)
    if not validated_updates:
        raise ValueError("At least one field (map, agent, player, patch) must be provided.")

    existing = load_corrections(path)
    merged_entries: dict[str, dict[str, Any]] = {}
    for k_vid, info in existing.items():
        merged_entries[k_vid] = {**info["fields"], **info["meta"]}

    cur = merged_entries.get(vid, {})
    cur.update(validated_updates)
    cur["updated_at"] = datetime.now(JST).isoformat(timespec="seconds")
    if by:
        cur["by"] = by
    if note is not None and note.strip():
        cur["note"] = note.strip()
    merged_entries[vid] = cur

    lines = [_CORRECTIONS_HEADER.rstrip(), "", "corrections:"]
    for k_vid, entry in merged_entries.items():
        lines.append(_format_flow_entry(k_vid, entry))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    return {"video_id": vid, "entry": cur, "path": str(path)}
