"""Unit tests for v2.3 blind Vision audit utilities."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from unittest.mock import MagicMock

from PIL import Image

from valorant_vod_db.audit import (
    apply_audit_fixes,
    apply_map_audit_fixes,
    base_video_id,
    build_confusion_matrix,
    classify_root_cause,
    create_contact_sheet,
    download_missing_thumbnails,
    find_existing_storyboards,
    find_existing_thumbnail,
    load_all_progress,
    save_batch_progress,
)
from valorant_vod_db.db import init_db, upsert_videos


def test_base_video_id_and_find_thumbnail(tmp_path: Path) -> None:
    assert base_video_id("abc123#m2") == "abc123"
    assert base_video_id("abc123__part1") == "abc123"
    assert base_video_id("abc123") == "abc123"

    thumb = tmp_path / "abc123.jpg"
    thumb.write_bytes(b"fakejpg")
    assert find_existing_thumbnail("abc123#m2", tmp_path) == thumb
    assert find_existing_thumbnail("missing", tmp_path) is None


def test_download_missing_thumbnails_aborts_on_consecutive_errors(tmp_path: Path) -> None:
    sess = MagicMock()
    resp_err = MagicMock(status_code=429, content=b"")
    sess.get.return_value = resp_err

    videos = [{"video_id": f"v{i}", "thumbnail_url": f"https://example.com/{i}.jpg"} for i in range(6)]
    res = download_missing_thumbnails(
        videos,
        tmp_path,
        sleep_sec=0.0,
        max_consecutive_errors=3,
        session=sess,
    )
    assert res["aborted_on_errors"] is True
    assert res["failed_count"] == 3
    assert sess.get.call_count == 3


def test_create_contact_sheet_blind_mapping(tmp_path: Path) -> None:
    thumbs = []
    for i in range(3):
        p = tmp_path / f"t{i}.jpg"
        Image.new("RGB", (120, 68), (20 * i, 50, 100)).save(p)
        thumbs.append({"video_id": f"vid_{i}", "thumb_path": str(p)})

    out_sheet = tmp_path / "sheet.jpg"
    mapping = create_contact_sheet(thumbs, out_sheet, cols=2, cell_w=240, cell_h=135)
    assert out_sheet.exists()
    assert [m["label"] for m in mapping] == ["#00", "#01", "#02"]
    assert [m["video_id"] for m in mapping] == ["vid_0", "vid_1", "vid_2"]


def test_classify_root_cause_and_confusion_matrix() -> None:
    ev_title = json.dumps({"agent": "title_match:viper"})
    ev_desc = json.dumps({"agent": "description_match:viper"})
    ev_s2 = json.dumps({"agent": "stage2:thumb_agent:Viper"})
    ev_s3 = json.dumps({"agent": "stage3:sb_agent:Viper"})
    ev_none = json.dumps({"agent": "no_match_in_title_desc_ocr; vision_api_key_not_configured"})

    assert classify_root_cause(ev_title)["stage"] == "text"
    assert "title_match" in classify_root_cause(ev_title)["match_detail"]
    assert classify_root_cause(ev_desc)["stage"] == "text"
    assert classify_root_cause(ev_s2)["stage"] == "thumbnail_vision"
    assert classify_root_cause(ev_s3)["stage"] == "storyboard"
    assert classify_root_cause(ev_none)["stage"] == "unidentified"

    cm = build_confusion_matrix([
        {"current_agent": "Viper", "blind_agent": "Clove"},
        {"current_agent": "Viper", "blind_agent": "Clove"},
        {"current_agent": "Viper", "blind_agent": "Chamber"},
        {"current_agent": "Jett", "blind_agent": "Jett"},
    ])
    assert cm["Viper"] == {"Clove": 2, "Chamber": 1}
    assert cm["Jett"] == {"Jett": 1}


def test_batch_progress_and_apply_audit_fixes(tmp_path: Path) -> None:
    pdir = tmp_path / "progress"
    save_batch_progress(pdir / "batch_01.json", [{"video_id": "v1", "blind_agent": "Clove"}])
    loaded = load_all_progress(pdir)
    assert loaded["v1"]["blind_agent"] == "Clove"

    db_path = tmp_path / "test.db"
    init_db(db_path)
    upsert_videos(db_path, [{
        "video_id": "v1",
        "url": "https://youtu.be/v1",
        "title": "Test",
        "channel": "Chan",
        "player": "Player1",
        "agent": "Viper",
        "map": "Ascent",
        "patch": "13.10",
        "published_at": "2026-11-20",
        "thumbnail_url": "https://i.ytimg.com/vi/v1/hqdefault.jpg",
        "views": 100,
        "confidence_json": json.dumps({"agent": "medium", "map": "high"}),
        "source_evidence": json.dumps({"agent": "description_match:viper"}),
    }])

    updated = apply_audit_fixes(db_path, [{
        "video_id": "v1",
        "new_agent": "Clove",
        "reason": "Clove icon + Clove HUD",
        "image_type": "thumbnail",
    }])
    assert updated == 1

    with sqlite3.connect(db_path) as conn:
        row = conn.execute("SELECT agent, confidence_json, source_evidence FROM videos WHERE video_id='v1'").fetchone()
    assert row[0] == "Clove"
    assert json.loads(row[1])["agent"] == "high"
    ev = json.loads(row[2])
    assert ev["agent_before_v2_3_audit"] == "description_match:viper"
    assert ev["audit_v2_3"]["new_agent"] == "Clove"


def test_map_audit_helpers_and_apply_fixes(tmp_path: Path) -> None:
    sb_dir = tmp_path / "storyboards"
    sb_dir.mkdir()
    sb0 = sb_dir / "v1_sb0.jpg"
    sb1 = sb_dir / "v1_sb1.jpg"
    sb0.write_bytes(b"sb0")
    sb1.write_bytes(b"sb1")
    assert find_existing_storyboards("v1#m1", sb_dir) == [sb0, sb1]
    assert find_existing_storyboards("missing", sb_dir) == []

    ev_title = json.dumps({"map": "title_match:lotus"})
    ev_s2 = json.dumps({"map": "stage2:thumb_map:Lotus"})
    ev_s3 = json.dumps({"map": "stage3:sb_map:Lotus"})
    ev_vis = json.dumps({"map": "no_match_in_title_desc_ocr; vision_api_key_not_configured; vision"})
    assert classify_root_cause(ev_title, field="map")["stage"] == "text"
    assert classify_root_cause(ev_s2, field="map")["stage"] == "thumbnail_vision"
    assert classify_root_cause(ev_s3, field="map")["stage"] == "storyboard"
    assert classify_root_cause(ev_vis, field="map")["stage"] == "thumbnail_vision"

    cm = build_confusion_matrix(
        [
            {"current_map": "Lotus", "blind_map": "Bind"},
            {"current_map": "Lotus", "blind_map": "Haven"},
            {"current_map": "Bind", "blind_map": "Lotus"},
        ],
        current_key="current_map",
        blind_key="blind_map",
    )
    assert cm["Lotus"] == {"Bind": 1, "Haven": 1}
    assert cm["Bind"] == {"Lotus": 1}

    db_path = tmp_path / "test_map.db"
    init_db(db_path)
    upsert_videos(db_path, [{
        "video_id": "v1",
        "url": "https://youtu.be/v1",
        "title": "Test Map",
        "channel": "Chan",
        "player": "Player1",
        "agent": "Clove",
        "map": "Lotus",
        "patch": "13.10",
        "published_at": "2026-11-20",
        "thumbnail_url": "https://i.ytimg.com/vi/v1/hqdefault.jpg",
        "views": 100,
        "confidence_json": json.dumps({"agent": "high", "map": "medium"}),
        "source_evidence": json.dumps({"agent": "title_match:clove", "map": "title_match:lotus"}),
    }])

    updated = apply_map_audit_fixes(db_path, [{
        "video_id": "v1",
        "new_map": "Bind",
        "reason": "Bind minimap with teleporters",
        "image_type": "thumbnail",
    }])
    assert updated == 1

    with sqlite3.connect(db_path) as conn:
        row = conn.execute("SELECT map, agent, confidence_json, source_evidence FROM videos WHERE video_id='v1'").fetchone()
    assert row[0] == "Bind"
    assert row[1] == "Clove"
    assert json.loads(row[2])["map"] == "high"
    ev = json.loads(row[3])
    assert ev["map_before_v2_6_audit"] == "title_match:lotus"
    assert ev["audit_v2_6"]["new_map"] == "Bind"
