import json
import sqlite3
from pathlib import Path

from valorant_vod_db.cli import main
from valorant_vod_db.db import compute_stats, delete_channels, init_db, search_videos, upsert_videos


def test_db_upsert_search_and_stats(tmp_path: Path):
    db_path = tmp_path / "test_vod.db"
    rows = [
        {
            "video_id": "v1",
            "url": "https://www.youtube.com/watch?v=v1",
            "title": "TenZ Jett Ascent Radiant",
            "channel": "Valorant DAILY",
            "player": "TenZ",
            "agent": "Jett",
            "map": "Ascent",
            "patch": "13.10",
            "published_at": "2026-11-20",
            "thumbnail_url": "https://example.com/v1.jpg",
            "views": 5000,
            "confidence_json": json.dumps(
                {"agent": "high", "map": "high", "player": "high", "patch": "medium"}
            ),
            "source_evidence": json.dumps({"agent": "title_match:jett"}),
        },
        {
            "video_id": "v2",
            "url": "https://www.youtube.com/watch?v=v2",
            "title": "Crazy Ranked Match",
            "channel": "Pro Games Vault",
            "player": "unknown",
            "agent": "unknown",
            "map": "Bind",
            "patch": "13.11",
            "published_at": "2026-12-01",
            "thumbnail_url": "https://example.com/v2.jpg",
            "views": 200,
            "confidence_json": json.dumps(
                {"agent": "none", "map": "high", "player": "none", "patch": "medium"}
            ),
            "source_evidence": json.dumps({"agent": "unknown"}),
        },
    ]
    assert upsert_videos(db_path, rows) == 2

    res = search_videos(db_path, agent="Jett", map_name="Ascent")
    assert len(res) == 1
    assert res[0]["video_id"] == "v1"

    stats = compute_stats(db_path)
    assert stats["total_videos"] == 2
    assert stats["field_rates"]["agent"]["rate_pct"] == 50.0
    assert stats["field_rates"]["map"]["rate_pct"] == 100.0
    assert stats["agent_counts"]["Jett"] == 1
    assert stats["agent_counts"]["unknown"] == 1


def test_cli_search_and_stats(tmp_path: Path, capsys):
    db_path = tmp_path / "cli_vod.db"
    upsert_videos(
        db_path,
        [
            {
                "video_id": "v1",
                "url": "https://www.youtube.com/watch?v=v1",
                "title": "Meiy Sova Haven",
                "channel": "Meiyの切り抜きch【公認】",
                "player": "Meiy",
                "agent": "Sova",
                "map": "Haven",
                "patch": "13.10",
                "published_at": "2026-11-25",
                "thumbnail_url": "https://example.com/v1.jpg",
                "views": 1200,
                "confidence_json": json.dumps(
                    {"agent": "high", "map": "high", "player": "high", "patch": "medium"}
                ),
                "source_evidence": json.dumps({}),
            }
        ],
    )
    assert main(["--db", str(db_path), "search", "--agent", "Sova", "--map", "Haven"]) == 0
    out = capsys.readouterr().out
    assert "Meiy Sova Haven" in out

    assert main(["--db", str(db_path), "stats"]) == 0
    out2 = capsys.readouterr().out
    assert "Total videos: 1" in out2


def test_start_sec_migration_search_and_delete_channels(tmp_path: Path, capsys):
    db_path = tmp_path / "migrate.db"
    # Create legacy table without start_sec
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE videos (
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
                confidence_json TEXT NOT NULL,
                source_evidence TEXT NOT NULL
            )
            """
        )
        conn.commit()

    init_db(db_path)
    upsert_videos(
        db_path,
        [
            {
                "video_id": "v1#m2",
                "url": "https://www.youtube.com/watch?v=v1",
                "title": "TenZ Jett Haven [Game 2]",
                "channel": "Valorant DAILY",
                "player": "TenZ",
                "agent": "Jett",
                "map": "Haven",
                "patch": "13.11",
                "published_at": "2026-12-01",
                "thumbnail_url": "https://example.com/v1.jpg",
                "views": 1000,
                "start_sec": 1845,
                "confidence_json": json.dumps({"agent": "high", "map": "high", "player": "high", "patch": "medium"}),
                "source_evidence": json.dumps({"split_evidence": "chapters:Game 2(t=1845s)"}),
            },
            {
                "video_id": "v_excl",
                "url": "https://www.youtube.com/watch?v=v_excl",
                "title": "Excluded Clip",
                "channel": "strikerval",
                "player": "strikerval",
                "agent": "Jett",
                "map": "Ascent",
                "patch": "13.11",
                "published_at": "2026-12-01",
                "thumbnail_url": "https://example.com/v_excl.jpg",
                "views": 500,
                "confidence_json": json.dumps({"agent": "high", "map": "high", "player": "high", "patch": "medium"}),
                "source_evidence": json.dumps({}),
            },
        ],
    )

    assert delete_channels(db_path, ["strikerval"]) == 1
    res = search_videos(db_path, agent="Jett")
    assert len(res) == 1
    assert res[0]["start_sec"] == 1845
    assert res[0]["url"] == "https://www.youtube.com/watch?v=v1&t=1845s"

    assert main(["--db", str(db_path), "search", "--agent", "Jett"]) == 0
    out = capsys.readouterr().out
    assert "t=1845s" in out
    assert "&t=1845s" in out


def test_compute_stats_stage_rates_and_conflicts(tmp_path: Path):
    db_path = tmp_path / "stage_stats.db"
    upsert_videos(
        db_path,
        [
            {
                "video_id": "s1",
                "url": "https://www.youtube.com/watch?v=s1",
                "title": "Sample 1",
                "channel": "Ch",
                "player": "TenZ",
                "agent": "Jett",
                "map": "unknown",
                "patch": "13.11",
                "published_at": "2026-12-01",
                "thumbnail_url": "",
                "views": 10,
                "confidence_json": json.dumps({"agent": "high", "map": "none", "player": "medium", "patch": "medium"}),
                "source_evidence": json.dumps({
                    "stages": {"agent": "baseline", "map": "none", "player": "stage1"},
                    "conflicts": {"map": {"candidates": [{"stage": "stage1", "value": "Bind"}, {"stage": "stage2", "value": "Haven"}]}},
                }),
            }
        ],
    )
    stats = compute_stats(db_path)
    assert stats["stage_rates"]["baseline"]["agent"]["identified"] == 1
    assert stats["stage_rates"]["baseline"]["player"]["identified"] == 0
    assert stats["stage_rates"]["stage1"]["player"]["identified"] == 1
    assert stats["conflicts_count"] == 1
