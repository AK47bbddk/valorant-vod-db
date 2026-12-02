"""SQLite database storage, search, and evaluation metrics for Valorant VODs."""

from __future__ import annotations

import json
import sqlite3
from collections import Counter
from pathlib import Path
from typing import Any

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


def upsert_videos(db_path: Path, videos: list[dict[str, Any]]) -> int:
    """Insert or update video records in SQLite. Returns number of upserted rows."""
    init_db(db_path)
    normalized = [{**v, "start_sec": v.get("start_sec")} for v in videos]
    sql = """
    INSERT INTO videos (
        video_id, url, title, channel, player, agent, map, patch,
        published_at, thumbnail_url, views, start_sec, confidence_json, source_evidence
    ) VALUES (
        :video_id, :url, :title, :channel, :player, :agent, :map, :patch,
        :published_at, :thumbnail_url, :views, :start_sec, :confidence_json, :source_evidence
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
    identified_counts = {f: 0 for f in fields}
    confidence_breakdown: dict[str, dict[str, int]] = {
        f: {"high": 0, "medium": 0, "low": 0, "none": 0} for f in fields
    }
    agent_counts: Counter[str] = Counter()
    channel_counts: Counter[str] = Counter()

    for r in rows:
        conf = json.loads(r["confidence_json"])
        for f in fields:
            if r[f] and r[f] != "unknown":
                identified_counts[f] += 1
            c_level = conf.get(f, "none")
            confidence_breakdown[f][c_level] = confidence_breakdown[f].get(c_level, 0) + 1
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

    return {
        "total_videos": total,
        "field_rates": field_rates,
        "confidence_breakdown": confidence_breakdown,
        "agent_counts": dict(
            sorted(full_agent_table.items(), key=lambda x: (-x[1], x[0]))
        ),
        "channel_counts": dict(channel_counts.most_common()),
    }
