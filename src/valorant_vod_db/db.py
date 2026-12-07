"""SQLite database storage, search, and evaluation metrics for Valorant VODs."""

from __future__ import annotations

import json
import sqlite3
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from valorant_vod_db.corrections import (
    apply_corrections_to_records,
    load_corrections,
    resolve_corrections_path,
)
from valorant_vod_db.dictionaries import AGENT_ALIASES

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS videos (
    video_id TEXT PRIMARY KEY,
    url TEXT NOT NULL,
    title TEXT NOT NULL,
    channel TEXT NOT NULL,
    player TEXT NOT NULL,
    agent TEXT NOT NULL,
    map TEXT NOT NULL,
    patch TEXT NOT NULL,
    published_at TEXT NOT NULL,
    thumbnail_url TEXT NOT NULL,
    views INTEGER NOT NULL DEFAULT 0,
    start_sec INTEGER,
    description TEXT NOT NULL DEFAULT '',
    chapters_json TEXT NOT NULL DEFAULT '[]',
    confidence_json TEXT NOT NULL,
    source_evidence TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_videos_agent ON videos(agent);
CREATE INDEX IF NOT EXISTS idx_videos_map ON videos(map);
CREATE INDEX IF NOT EXISTS idx_videos_patch ON videos(patch);
CREATE INDEX IF NOT EXISTS idx_videos_player ON videos(player);
"""


def init_db(db_path: Path) -> None:
    """Create the SQLite database and videos table if they do not exist, migrating schema if needed."""
    with sqlite3.connect(db_path) as conn:
        conn.executescript(SCHEMA_SQL)
        cols = {row[1] for row in conn.execute("PRAGMA table_info(videos)").fetchall()}
        if "start_sec" not in cols:
            conn.execute("ALTER TABLE videos ADD COLUMN start_sec INTEGER")
        if "description" not in cols:
            conn.execute("ALTER TABLE videos ADD COLUMN description TEXT NOT NULL DEFAULT ''")
        if "chapters_json" not in cols:
            conn.execute("ALTER TABLE videos ADD COLUMN chapters_json TEXT NOT NULL DEFAULT '[]'")
        conn.commit()


def delete_channels(db_path: Path, channels: list[str]) -> int:
    """Delete all video rows belonging to the given channel names. Returns deleted row count."""
    if not channels or not db_path.exists():
        return 0
    init_db(db_path)
    placeholders = ",".join("?" for _ in channels)
    with sqlite3.connect(db_path) as conn:
        cur = conn.execute(f"DELETE FROM videos WHERE channel IN ({placeholders})", channels)
        conn.commit()
        return cur.rowcount


def delete_videos(db_path: Path, video_ids: list[str]) -> int:
    """Delete video rows matching the given video_ids. Returns deleted row count."""
    if not video_ids or not db_path.exists():
        return 0
    init_db(db_path)
    placeholders = ",".join("?" for _ in video_ids)
    with sqlite3.connect(db_path) as conn:
        cur = conn.execute(f"DELETE FROM videos WHERE video_id IN ({placeholders})", video_ids)
        conn.commit()
        return cur.rowcount


def upsert_videos(
    db_path: Path,
    videos: list[dict[str, Any]],
    corrections_path: Path | None = None,
) -> int:
    """Insert or update video records in SQLite. Returns number of upserted rows."""
    init_db(db_path)
    normalized = [
        {
            **v,
            "start_sec": v.get("start_sec"),
            "description": v.get("description") or "",
            "chapters_json": v.get("chapters_json") or "[]",
        }
        for v in videos
    ]
    corr_path = resolve_corrections_path(db_path, corrections_path)
    corrections = load_corrections(corr_path)
    if corrections:
        normalized = apply_corrections_to_records(normalized, corrections)
    sql = """
    INSERT INTO videos (
        video_id, url, title, channel, player, agent, map, patch,
        published_at, thumbnail_url, views, start_sec, description, chapters_json,
        confidence_json, source_evidence
    ) VALUES (
        :video_id, :url, :title, :channel, :player, :agent, :map, :patch,
        :published_at, :thumbnail_url, :views, :start_sec, :description, :chapters_json,
        :confidence_json, :source_evidence
    )
    ON CONFLICT(video_id) DO UPDATE SET
        url=excluded.url,
        title=excluded.title,
        channel=excluded.channel,
        player=excluded.player,
        agent=excluded.agent,
        map=excluded.map,
        patch=excluded.patch,
        published_at=excluded.published_at,
        thumbnail_url=excluded.thumbnail_url,
        views=excluded.views,
        start_sec=excluded.start_sec,
        description=excluded.description,
        chapters_json=excluded.chapters_json,
        confidence_json=excluded.confidence_json,
        source_evidence=excluded.source_evidence
    """
    with sqlite3.connect(db_path) as conn:
        conn.executemany(sql, normalized)
        conn.commit()
    return len(normalized)


def search_videos(
    db_path: Path,
    agent: str | None = None,
    map_name: str | None = None,
    patch: str | None = None,
    player: str | None = None,
    query: str | None = None,
    limit: int = 100,
) -> list[dict[str, Any]]:
    """Search videos by agent, map, patch, player, and/or title substring."""
    clauses: list[str] = []
    params: list[Any] = []

    if agent:
        clauses.append("LOWER(agent) = LOWER(?)")
        params.append(agent)
    if map_name:
        clauses.append("LOWER(map) = LOWER(?)")
        params.append(map_name)
    if patch:
        clauses.append("LOWER(patch) = LOWER(?)")
        params.append(patch)
    if player:
        clauses.append("LOWER(player) LIKE LOWER(?)")
        params.append(f"%{player}%")
    if query:
        clauses.append("LOWER(title) LIKE LOWER(?)")
        params.append(f"%{query}%")

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    sql = f"""
    SELECT video_id, url, title, channel, player, agent, map, patch,
           published_at, thumbnail_url, views, start_sec, confidence_json, source_evidence
    FROM videos
    {where_sql}
    ORDER BY published_at DESC, views DESC
    LIMIT ?
    """
    params.append(limit)

    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(sql, params).fetchall()
    results = []
    for r in rows:
        item = dict(r)
        if item.get("start_sec") is not None and "&t=" not in item["url"] and "?t=" not in item["url"]:
            sep = "&" if "?" in item["url"] else "?"
            item["url"] = f"{item['url']}{sep}t={int(item['start_sec'])}s"
        results.append(item)
    return results


def get_filter_options(db_path: Path) -> dict[str, list[str]]:
    """Return distinct non-unknown values for dropdown filters."""
    with sqlite3.connect(db_path) as conn:
        agents = [
            r[0]
            for r in conn.execute(
                "SELECT DISTINCT agent FROM videos WHERE agent != 'unknown' ORDER BY agent"
            )
        ]
        maps = [
            r[0]
            for r in conn.execute(
                "SELECT DISTINCT map FROM videos WHERE map != 'unknown' ORDER BY map"
            )
        ]
        patches = [
            r[0]
            for r in conn.execute(
                "SELECT DISTINCT patch FROM videos WHERE patch != 'unknown' ORDER BY patch DESC"
            )
        ]
        players = [
            r[0]
            for r in conn.execute(
                "SELECT DISTINCT player FROM videos WHERE player != 'unknown' ORDER BY player"
            )
        ]
    return {"agents": agents, "maps": maps, "patches": patches, "players": players}


def compute_stats(db_path: Path) -> dict[str, Any]:
    """Compute field identification rates, confidence breakdowns, and agent counts."""
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute("SELECT * FROM videos").fetchall()

    total = len(rows)
    fields = ["agent", "map", "player", "patch"]
    id_fields = ["agent", "map", "player"]
    stages_order = ["baseline", "stage1", "stage2", "stage3"]
    stage_idx = {s: i for i, s in enumerate(stages_order)}

    identified_counts = {f: 0 for f in fields}
    confidence_breakdown: dict[str, dict[str, int]] = {
        f: {"high": 0, "medium": 0, "low": 0, "none": 0} for f in fields
    }
    stage_cum_counts: dict[str, dict[str, int]] = {
        s: {f: 0 for f in id_fields} for s in stages_order
    }
    stage_new_counts: dict[str, dict[str, int]] = {
        s: {f: 0 for f in id_fields} for s in stages_order
    }
    conflicts: list[dict[str, Any]] = []
    agent_counts: Counter[str] = Counter()
    channel_counts: Counter[str] = Counter()

    for r in rows:
        conf = json.loads(r["confidence_json"])
        try:
            ev = json.loads(r["source_evidence"])
            if not isinstance(ev, dict):
                ev = {}
        except Exception:
            ev = {}
        stages_map = ev.get("stages") or {}
        for f in fields:
            is_id = bool(r[f] and r[f] != "unknown")
            if is_id:
                identified_counts[f] += 1
            c_level = conf.get(f, "none")
            confidence_breakdown[f][c_level] = confidence_breakdown[f].get(c_level, 0) + 1
            if f in id_fields and is_id:
                st = stages_map.get(f, "baseline")
                idx = stage_idx.get(st, 0)
                stage_new_counts[stages_order[idx]][f] += 1
                for s_i in range(idx, len(stages_order)):
                    stage_cum_counts[stages_order[s_i]][f] += 1
        ev_conflicts = ev.get("conflicts") or {}
        if isinstance(ev_conflicts, dict):
            for cf_field, cf_info in ev_conflicts.items():
                conflicts.append({"video_id": r["video_id"], "field": cf_field, "detail": cf_info})
        agent_counts[r["agent"]] += 1
        channel_counts[r["channel"]] += 1

    # Include all 30 known agents so low-pick-rate / 0-count agents are visible
    full_agent_table: dict[str, int] = {a: agent_counts.get(a, 0) for a in AGENT_ALIASES}
    if "unknown" in agent_counts:
        full_agent_table["unknown"] = agent_counts["unknown"]

    field_rates = {
        f: {
            "identified": identified_counts[f],
            "total": total,
            "rate_pct": round((identified_counts[f] / total) * 100, 1) if total else 0.0,
        }
        for f in fields
    }
    stage_rates = {
        s: {
            f: {
                "identified": stage_cum_counts[s][f],
                "added": stage_new_counts[s][f],
                "total": total,
                "rate_pct": round((stage_cum_counts[s][f] / total) * 100, 1) if total else 0.0,
            }
            for f in id_fields
        }
        for s in stages_order
    }

    return {
        "total_videos": total,
        "field_rates": field_rates,
        "stage_rates": stage_rates,
        "conflicts_count": len(conflicts),
        "conflicts": conflicts,
        "confidence_breakdown": confidence_breakdown,
        "agent_counts": dict(
            sorted(full_agent_table.items(), key=lambda x: (-x[1], x[0]))
        ),
        "channel_counts": dict(channel_counts.most_common()),
    }


def get_existing_video_ids(db_path: Path) -> set[str]:
    """Return all video_ids (and base video_ids without #mN) currently stored in SQLite."""
    if not db_path.exists():
        return set()
    init_db(db_path)
    with sqlite3.connect(db_path) as conn:
        rows = conn.execute("SELECT video_id FROM videos").fetchall()
    ids: set[str] = set()
    for (vid,) in rows:
        ids.add(vid)
        ids.add(vid.split("#", 1)[0])
    return ids


def export_confirmed_videos(
    db_path: Path,
    out_json_path: Path,
    corrections_path: Path | None = None,
) -> dict[str, Any]:
    """Export confirmed-only videos (all required fields identified) to JSON and companion JS.

    Admin corrections in corrections.yaml take highest priority over DB values before filtering.
    """
    init_db(db_path)
    corr_path = resolve_corrections_path(db_path, corrections_path)
    corrections = load_corrections(corr_path)

    sql = """
    SELECT video_id, url, title, channel, player, agent, map, patch,
           published_at, thumbnail_url, views, start_sec
    FROM videos
    ORDER BY published_at DESC, views DESC
    """
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(sql).fetchall()

    def _is_field_confirmed(val: Any) -> bool:
        return bool(val and str(val).strip() and str(val).strip().lower() != "unknown")

    videos: list[dict[str, Any]] = []
    for r in rows:
        item = dict(r)
        corr = corrections.get(item["video_id"])
        if corr:
            for field, val in corr["fields"].items():
                item[field] = val
        if not all(
            _is_field_confirmed(item.get(f)) for f in ("agent", "map", "player", "patch")
        ):
            continue
        start_sec = item.get("start_sec")
        url = item["url"]
        if start_sec is not None and "&t=" not in url and "?t=" not in url:
            sep = "&" if "?" in url else "?"
            url = f"{url}{sep}t={int(start_sec)}s"
        videos.append(
            {
                "video_id": item["video_id"],
                "title": item["title"],
                "url": url,
                "channel": item["channel"],
                "player": item["player"],
                "agent": item["agent"],
                "map": item["map"],
                "patch": item["patch"],
                "published_at": item["published_at"],
                "thumbnail_url": item["thumbnail_url"],
                "views": int(item["views"] or 0),
                "start_sec": start_sec,
            }
        )

    payload = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "total": len(videos),
        "videos": videos,
    }
    out_json_path.parent.mkdir(parents=True, exist_ok=True)
    json_text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    out_json_path.write_text(json_text, encoding="utf-8")

    # Companion JS allows opening site/index.html directly via file:// without a local server
    out_js_path = out_json_path.with_suffix(".js")
    out_js_path.write_text(f"window.VOD_DB_DATA = {json_text.strip()};\n", encoding="utf-8")

    return payload
