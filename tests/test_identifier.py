import json
from pathlib import Path

from valorant_vod_db.dictionaries import load_players_dictionary, load_teams_dictionary
from valorant_vod_db.identifier import (
    apply_title_template,
    apply_v14_players_to_db,
    build_player_handles_dict,
    extract_social_handles,
    fuse_field_candidates,
    identify_videos,
    infer_patch,
    learn_channel_title_templates,
    load_patch_table,
    match_player_v14_text,
)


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


def test_fuse_field_candidates_rules():
    # Higher confidence wins regardless of stage
    val, conf, _, stage, conflict = fuse_field_candidates([
        {"value": "Jett", "confidence": "medium", "evidence": "desc", "stage": "stage1"},
        {"value": "Neon", "confidence": "high", "evidence": "vis", "stage": "stage2"},
    ])
    assert val == "Neon"
    assert conf == "high"
    assert stage == "stage2"
    assert conflict is None

    # Tie on high confidence -> earlier stage wins
    val, conf, _, stage, conflict = fuse_field_candidates([
        {"value": "Jett", "confidence": "high", "evidence": "title", "stage": "baseline"},
        {"value": "Neon", "confidence": "high", "evidence": "vis", "stage": "stage2"},
    ])
    assert val == "Jett"
    assert stage == "baseline"
    assert conflict is None

    # Disagreement where neither is high -> unknown + conflict
    val, conf, ev, stage, conflict = fuse_field_candidates([
        {"value": "Ascent", "confidence": "medium", "evidence": "desc", "stage": "stage1"},
        {"value": "Bind", "confidence": "medium", "evidence": "vis", "stage": "stage2"},
    ])
    assert val == "unknown"
    assert conf == "none"
    assert stage == "none"
    assert ev.startswith("conflict:")
    assert conflict is not None
    assert len(conflict["candidates"]) == 2


def test_social_handle_extraction_and_dict():
    text = (
        "Follow TenZ: https://twitch.tv/TenZ https://x.com/TenZOfficial "
        "https://www.youtube.com/@TenZ Official: https://x.com/playvalorant"
    )
    handles = extract_social_handles(text)
    assert ("twitch", "tenz") in handles
    assert ("x", "tenzofficial") in handles
    assert ("youtube", "tenz") in handles
    assert ("x", "playvalorant") not in handles

    rows = [
        {
            "channel": "ChA",
            "player": "TenZ",
            "description": "https://twitch.tv/tenz https://x.com/ChA_official",
            "source_evidence": json.dumps({"player": "title_match:tenz"}),
        },
        {
            "channel": "ChA",
            "player": "unknown",
            "description": "https://x.com/ChA_official",
        },
        {
            "channel": "ChA",
            "player": "unknown",
            "description": "https://x.com/ChA_official",
        },
        {
            "channel": "ChA",
            "player": "unknown",
            "description": "https://x.com/ChA_official",
        },
    ]
    hmap = build_player_handles_dict(rows)
    assert hmap == {"twitch/tenz": "TenZ"}


def test_channel_title_template_uniqueness():
    rows = [
        {"channel": "UniformCh", "player": "Oxy", "title": "CRAZY CLUTCH - SEN Oxy [NA] #MatchMVP"},
        {"channel": "UniformCh", "player": "TenZ", "title": "INSANE AIM - T1 TenZ [APAC] #MatchMVP"},
        {"channel": "MixedCh", "player": "Oxy", "title": "SEN Oxy on Jett | 30 Kills"},
        {"channel": "MixedCh", "player": "TenZ", "title": "INSANE AIM - T1 TenZ [APAC]"},
    ]
    templates = learn_channel_title_templates(rows)
    assert "UniformCh" in templates
    assert "MixedCh" not in templates
    assert apply_title_template("WHAT A GAME - M8 Ruxic [EU] #MatchMVP", templates["UniformCh"]) == "Ruxic"


def test_pending_vision_includes_player_only_unknown(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)

    pending_path = tmp_path / "pending_vision.json"
    sample = [
        {
            "video_id": "p_only",
            "url": "https://www.youtube.com/watch?v=p_only",
            "title": "Jett Ascent Ranked Gameplay",
            "description": "",
            "channel": "SomeChannel",
            "published_at": "2026-12-01",
            "thumbnail_url": "https://i.ytimg.com/vi/p_only/maxresdefault.jpg",
            "thumbnail_path": None,
            "views": 100,
        }
    ]
    enriched = identify_videos(
        sample,
        patch_table_path=Path("patch_table.yaml"),
        pending_vision_path=pending_path,
        use_ocr=False,
    )
    assert enriched[0]["agent"] == "Jett"
    assert enriched[0]["map"] == "Ascent"
    assert enriched[0]["player"] == "unknown"
    pending = json.loads(pending_path.read_text(encoding="utf-8"))
    assert len(pending) == 1
    assert pending[0]["missing_fields"] == ["player"]


def test_apply_vision_stages_to_db_resolves_conflict_and_records_notes(tmp_path: Path):
    import sqlite3
    from valorant_vod_db.db import init_db, upsert_videos
    from valorant_vod_db.identifier import apply_vision_stages_to_db

    db_path = tmp_path / "test_vod.db"
    init_db(db_path)
    upsert_videos(
        db_path,
        [
            {
                "video_id": "v1",
                "url": "https://www.youtube.com/watch?v=v1",
                "title": "Sample VOD",
                "channel": "TestCh",
                "published_at": "2026-12-01",
                "duration_sec": 1800,
                "start_sec": None,
                "agent": "Jett",
                "map": "unknown",
                "patch": "11.10",
                "player": "unknown",
                "rank_tier": "Radiant",
                "views": 100,
                "thumbnail_url": "https://example.com/v1.jpg",
                "source_evidence": json.dumps(
                    {
                        "agent": "title_match:jett",
                        "stages": {"agent": "baseline", "map": "none", "player": "none"},
                        "conflicts": {
                            "player": {
                                "candidates": [
                                    {"value": "Ion", "confidence": "medium", "evidence": "stage1:handle", "stage": "stage1"},
                                    {"value": "ion2x", "confidence": "medium", "evidence": "stage1:template", "stage": "stage1"},
                                ]
                            }
                        },
                    }
                ),
                "confidence_json": json.dumps({"agent": "high", "map": "none", "player": "none", "patch": "medium"}),
                "description": "",
                "chapters_json": "[]",
            }
        ],
    )

    s2 = {
        "v1": {
            "player": {"value": "ion2x", "confidence": "high", "evidence": "stage2:thumb_text:ION2X"},
            "map": {"value": "unknown", "confidence": "none", "evidence": "stage2:blurred_bg"},
        }
    }
    s3 = {
        "v1": {
            "map": {"value": "Ascent", "confidence": "high", "evidence": "stage3:sb_minimap:Ascent"},
        }
    }

    summary = apply_vision_stages_to_db(db_path, s2, s3)
    assert summary["resolved_conflicts"] == 1
    assert summary["stage2_added"]["player"] == 1
    assert summary["stage3_added"]["map"] == 1

    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute("SELECT * FROM videos WHERE video_id='v1'").fetchone()
    assert row["player"] == "ion2x"
    assert row["map"] == "Ascent"
    ev = json.loads(row["source_evidence"])
    assert ev["stages"]["player"] == "stage2"
    assert ev["stages"]["map"] == "stage3"
    assert "conflicts" not in ev
    assert ev["vision_notes"]["stage2_map"] == "stage2:blurred_bg"


def test_match_player_v14_patterns_and_guards():
    pl = load_players_dictionary(Path("players.yaml"))["lookup"]
    tl = load_teams_dictionary(Path("teams.yaml"))["lookup"]

    # Pattern 1: dash + team + player, and dash + player, stripping [EU]/[APAC]
    c1 = match_player_v14_text("THAT'S WHAT HE DOES! - M8 Ruxic [EU] #MatchMVP", pl, tl)
    assert c1[0]["value"] == "Ruxic"
    assert c1[0]["pattern"] == "pattern1"

    c2 = match_player_v14_text("OUTSTANDING! - kabzi [EU] #MatchMVP", pl, tl)
    assert c2[0]["value"] == "kabzi"

    # Bracketed [ Bind - Neon ] must not match agent Neon as player
    c3 = match_player_v14_text("SIB Dokja - [ Bind - Neon ] #matchmvp", pl, tl)
    assert c3 == []

    # Pattern 2: team + player without hyphen, including possessive & opponent clause guard
    c4 = match_player_v14_text("MVP! LIQUID JAMPPI PRO 27+ KILLS SOVA", pl, tl)
    assert c4[0]["value"] == "Jamppi"
    assert c4[0]["pattern"] == "pattern2"

    c5 = match_player_v14_text("SEN OXY's INSANE NEON! 25 Kills with Canezerra", pl, tl)
    assert c5[0]["value"] == "OXY"

    c6 = match_player_v14_text("KRÜ DANTE 27 KILLS RANKED POV JETT (vs C9 v1c)", pl, tl)
    assert c6 == []

    # Pattern 3: standalone + FPS suffix stripping + common-word context guard
    c7 = match_player_v14_text("MVP! 22 KILLS! ZANDERFPS ASTRA SUMMIT", pl, tl)
    assert c7[0]["value"] == "Zander"

    # Common word without context -> rejected; with context -> adopted with cooccur evidence
    assert match_player_v14_text("A Day in the Life", pl, tl) == []
    c8 = match_player_v14_text("Life Jett 30 KILLS Gameplay", pl, tl)
    assert c8[0]["value"] == "Life"
    assert "cooccur=" in c8[0]["evidence"]

    # Agent name Neon is never adopted as standalone player
    assert match_player_v14_text("Neon 30 KILLS Ranked VOD", pl, tl) == []


def test_apply_v14_players_to_db_overwrite_and_conflict(tmp_path: Path):
    import sqlite3
    from valorant_vod_db.db import init_db, upsert_videos

    db_path = tmp_path / "test_v14.db"
    init_db(db_path)
    upsert_videos(
        db_path,
        [
            {
                "video_id": "u1",
                "url": "https://example.com/u1",
                "title": "MVP! LOUD QCK JETT RADIANT GAMEPLAY",
                "channel": "Valorant Day",
                "player": "unknown",
                "agent": "Jett",
                "map": "Icebox",
                "patch": "13.10",
                "published_at": "2026-11-01",
                "thumbnail_url": "",
                "views": 100,
                "start_sec": None,
                "confidence_json": json.dumps({"agent": "high", "map": "high", "player": "none"}),
                "source_evidence": json.dumps({"player": "no_match", "stages": {"player": "none"}}),
                "description": "",
                "chapters_json": "[]",
            },
            {
                "video_id": "m1",
                "url": "https://example.com/m1",
                "title": "100T Timotino POV Phoenix on Ascent",
                "channel": "Ch",
                "player": "TenZ",
                "agent": "Phoenix",
                "map": "Ascent",
                "patch": "13.10",
                "published_at": "2026-11-01",
                "thumbnail_url": "",
                "views": 100,
                "start_sec": None,
                "confidence_json": json.dumps({"agent": "high", "map": "high", "player": "medium"}),
                "source_evidence": json.dumps({"player": "description_match:tenz", "stages": {"player": "baseline"}}),
                "description": "",
                "chapters_json": "[]",
            },
            {
                "video_id": "c1",
                "url": "https://example.com/c1",
                "title": "Duo Canezerra & OXY Dominate Lobby",
                "channel": "Ch",
                "player": "Oxy",
                "agent": "Iso",
                "map": "Ascent",
                "patch": "13.10",
                "published_at": "2026-11-01",
                "thumbnail_url": "",
                "views": 100,
                "start_sec": None,
                "confidence_json": json.dumps({"agent": "high", "map": "high", "player": "high"}),
                "source_evidence": json.dumps({"player": "title_match:oxy", "stages": {"player": "baseline"}}),
                "description": "",
                "chapters_json": "[]",
            },
        ],
    )

    res = apply_v14_players_to_db(db_path, raw_cache_path=tmp_path / "missing.json", dry_run=False)
    assert res["before_identified"] == 2
    assert res["after_identified"] == 3
    assert len(res["newly_identified"]) == 1
    assert len(res["overwrites"]) == 1
    assert res["overwrites"][0]["new_player"] == "Timotino"
    assert len(res["conflicts"]) == 1
    assert res["conflicts"][0]["video_id"] == "c1"

    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        rows = {r["video_id"]: dict(r) for r in conn.execute("SELECT * FROM videos").fetchall()}
    assert rows["u1"]["player"] == "qck"
    assert rows["m1"]["player"] == "Timotino"
    assert rows["c1"]["player"] == "Oxy"
    assert "player" in json.loads(rows["c1"]["source_evidence"])["conflicts"]
