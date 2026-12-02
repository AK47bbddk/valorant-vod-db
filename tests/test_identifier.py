import json
from pathlib import Path

from valorant_vod_db.identifier import identify_videos, infer_patch, load_patch_table


def test_infer_patch_medium_confidence():
    patch_table = load_patch_table(Path("patch_table.yaml"))
    patch, conf, evidence = infer_patch("2026-11-15", patch_table)
    assert patch == "13.10"
    assert conf == "medium"
    assert "patch_table:13.10" in evidence


def test_infer_patch_unknown():
    patch_table = load_patch_table(Path("patch_table.yaml"))
    patch, conf, _ = infer_patch("unknown", patch_table)
    assert patch == "unknown"
    assert conf == "none"


def test_identify_videos_unknown_and_pending_vision(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)

    pending_path = tmp_path / "pending_vision.json"
    sample = [
        {
            "video_id": "abc123",
            "url": "https://www.youtube.com/watch?v=abc123",
            "title": "INSANE CLUTCH IN RADIANT!",
            "description": "Watch live on twitch",
            "channel": "Meiyの切り抜きch【公認】",
            "channel_rank_tier": "Immortal+",
            "channel_fixed_player": "Meiy",
            "published_at": "2026-12-01",
            "thumbnail_url": "https://i.ytimg.com/vi/abc123/maxresdefault.jpg",
            "thumbnail_path": None,
            "views": 1000,
        }
    ]
    enriched = identify_videos(
        sample,
        patch_table_path=Path("patch_table.yaml"),
        pending_vision_path=pending_path,
        use_ocr=False,
    )
    assert len(enriched) == 1
    row = enriched[0]
    assert row["agent"] == "unknown"
    assert row["map"] == "unknown"
    assert row["player"] == "Meiy"
    assert row["patch"] == "13.11"
    conf = json.loads(row["confidence_json"])
    assert conf["agent"] == "none"
    assert conf["player"] == "high"
    assert conf["patch"] == "medium"

    pending = json.loads(pending_path.read_text(encoding="utf-8"))
    assert len(pending) == 1
    assert pending[0]["video_id"] == "abc123"
    assert pending[0]["missing_fields"] == ["agent", "map"]
