import json
from pathlib import Path

from valorant_vod_db.cli import main
from valorant_vod_db.db import compute_stats, search_videos, upsert_videos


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
