import json
from pathlib import Path

from valorant_vod_db.db import export_confirmed_videos, upsert_videos


def test_export_confirmed_videos_filters_unknown_and_adds_timestamp(tmp_path: Path):
    db_path = tmp_path / "test.db"
    out_json = tmp_path / "site" / "data" / "videos.json"

    upsert_videos(
        db_path,
        [
            {
                "video_id": "v1",
                "url": "https://www.youtube.com/watch?v=v1",
                "title": "TenZ Jett Ascent",
                "channel": "TenZ",
                "player": "TenZ",
                "agent": "Jett",
                "map": "Ascent",
                "patch": "13.10",
                "published_at": "2026-12-01",
                "thumbnail_url": "https://i.ytimg.com/vi/v1/hqdefault.jpg",
                "views": 1234,
                "start_sec": 120,
                "confidence_json": "{}",
                "source_evidence": "{}",
            },
            {
                "video_id": "v2",
                "url": "https://www.youtube.com/watch?v=v2",
                "title": "Unresolved Map",
                "channel": "TenZ",
                "player": "TenZ",
                "agent": "Jett",
                "map": "unknown",
                "patch": "13.10",
                "published_at": "2026-12-02",
                "thumbnail_url": "https://i.ytimg.com/vi/v2/hqdefault.jpg",
                "views": 500,
                "start_sec": None,
                "confidence_json": "{}",
                "source_evidence": "{}",
            },
        ],
    )

    payload = export_confirmed_videos(db_path, out_json)
    assert payload["total"] == 1
    assert len(payload["videos"]) == 1
    v = payload["videos"][0]
    assert v["video_id"] == "v1"
    assert v["url"] == "https://www.youtube.com/watch?v=v1&t=120s"

    written = json.loads(out_json.read_text(encoding="utf-8"))
    assert written["total"] == 1
    assert out_json.with_suffix(".js").exists()
