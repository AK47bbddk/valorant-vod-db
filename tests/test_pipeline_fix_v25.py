"""Unit and regression tests for v2.5 pipeline permanent fixes."""

from __future__ import annotations

import json
from pathlib import Path

from valorant_vod_db.collector import detect_non_ranked_mode, detect_non_valorant_game
from valorant_vod_db.dictionaries import AGENT_ALIASES
from valorant_vod_db.identifier import (
    _identify_field_from_texts,
    chapters_to_text,
    clean_description_for_agent_match,
    fuse_field_candidates,
    identify_videos,
    match_agent_from_description,
    match_agent_from_title,
)


def test_description_gear_and_boilerplate_excluded():
    gear_descriptions = [
        "Mouse: Razer Viper Mini (Wired) -- Previously: Lamzu Maya X and Gpro Superlight",
        "Mouse: Razer Viper V4 Pro White",
        "- mouse: Razer Viper Mini",
        "Mouse: RAZER Viper V3 Pro",
        "Mouse: viper v4 pro",
        "Mouse: Viper V3 Pro",
        "Razer Viper Mini",
        "Used my razer viper for this match",
        "Sens: 0.23 800 DPI\nCrosshair: 0;P;c;5\nKeyboard: Wooting 60HE",
        "#valorant #clove #viper #veto #split",
        "Settings & Info:\nPlayers: SEN Canezerra & Oxy\nAgents: Phoenix & Fade\nMap: Corrode",
        "Credit: https://twitch.tv/viper_fps\nFollow https://x.com/jett",
    ]
    for desc in gear_descriptions:
        val, alias = match_agent_from_description(desc)
        assert val is None, f"Expected None for gear/boilerplate desc, got {val} ({alias}) in {desc!r}"

    # Non-gear gameplay description still matches at clean_description level
    cleaned = clean_description_for_agent_match(
        "Oxy plays Chamber on Sunset.\nMouse: Razer Viper Mini\n#clove"
    )
    assert "Chamber" in cleaned
    assert "Viper" not in cleaned
    assert "clove" not in cleaned


def test_description_only_agent_goes_to_pending_unless_corroborated(tmp_path: Path):
    pending_path = tmp_path / "pending.json"
    videos = [
        {
            "video_id": "desc_only_1",
            "title": "INSANE 35 KILLS! - C9 OXY [NA] #MatchMVP",
            "description": "Oxy plays Chamber on Sunset.\nMouse: Razer Viper Mini",
            "channel": "Radiant VODS",
            "published_at": "2026-03-01",
            "url": "https://www.youtube.com/watch?v=desc_only_1",
        },
        {
            "video_id": "desc_plus_chap_1",
            "title": "INSANE 35 KILLS! - C9 OXY [NA] #MatchMVP",
            "description": "Oxy plays Chamber on Sunset.",
            "chapters": [{"start_time": 0, "title": "Chamber Defense"}],
            "channel": "Radiant VODS",
            "published_at": "2026-03-01",
            "url": "https://www.youtube.com/watch?v=desc_plus_chap_1",
        },
    ]
    enriched = identify_videos(
        videos,
        patch_table_path=Path("patch_table.yaml"),
        pending_vision_path=pending_path,
        use_ocr=False,
    )
    by_id = {r["video_id"]: r for r in enriched}

    # Description-only -> unknown + queued for pending_vision
    assert by_id["desc_only_1"]["agent"] == "unknown"
    conf_1 = json.loads(by_id["desc_only_1"]["confidence_json"])
    assert conf_1["agent"] == "none"

    # Description + chapters -> confirmed medium
    assert by_id["desc_plus_chap_1"]["agent"] == "Chamber"
    conf_2 = json.loads(by_id["desc_plus_chap_1"]["confidence_json"])
    assert conf_2["agent"] == "medium"

    pending = json.loads(pending_path.read_text(encoding="utf-8"))
    pending_ids = {p["video_id"] for p in pending}
    assert "desc_only_1" in pending_ids


def test_title_match_multi_agent_pov_and_idiom_guards():
    assert match_agent_from_title("When the Sova Main Plays Fade... SEN brawk Goes MVP")[0] == "Fade"
    assert match_agent_from_title("SEN TenZ Clove vs Aspas Jett")[0] == "Clove"
    assert match_agent_from_title("INSANE 40K! - C9 OXY Clove w/ Zellsis Vyse")[0] == "Clove"
    assert match_agent_from_title("100% KAST with Fade! - nikku [APAC] #MatchMVP")[0] == "Fade"
    assert match_agent_from_title("OXY INSANE CLUTCH (ft. Zellsis Jett)")[0] is None
    assert match_agent_from_title("Grand Finals Map Veto Breakdown")[0] is None
    assert match_agent_from_title("Crazy Fade Away Sheriff Shot")[0] is None
    assert match_agent_from_title("Sage Mode Activated in Ranked")[0] is None


def test_non_valorant_game_exclusion_is_conservative():
    # Real GTA 6 cases from AUDIT_REPORT.md
    excl1, reason1 = detect_non_ranked_mode("IShowSpeed STEALS an Old Lady's Scooter in GTA 6 😭💀", "")
    excl2, reason2 = detect_non_ranked_mode("IShowSpeed Tests GTA 6's INSANE NPC AI", "")
    assert excl1 and reason1.startswith("non_valorant_game:")
    assert excl2 and reason2.startswith("non_valorant_game:")

    # Other games without Valorant signal
    assert detect_non_valorant_game("Fortnite Zero Build Ranked Win", "")[0] is True
    assert detect_non_valorant_game("CS2 Mirage 30 Kills POV", "")[0] is True

    # Conservative: Valorant signal present -> NOT excluded
    assert detect_non_valorant_game("Ex-CS:GO Pro Plays Valorant Ranked", "")[0] is False
    assert detect_non_valorant_game("CS2 vs Valorant Aim Comparison", "Radiant gameplay")[0] is False
    # Deadlock is a Valorant agent -> NOT excluded
    assert detect_non_ranked_mode("INSANE Deadlock Gameplay on Bind! - Valorant", "")[0] is False


def test_audit_regression_ground_truth():
    fixture_path = Path("tests/fixtures/audit_regression_ground_truth.json")
    records = json.loads(fixture_path.read_text(encoding="utf-8"))
    assert len(records) == 1220

    viper_19_ids = {
        "-CrFQ1Nh2Ho", "1RtLLw59d20", "2-uhh_M5x6A", "6l5ok-OIDBU", "BNB2AqAfAQI",
        "C0eIGCnHbT4", "FOb1BS607LA", "Kx-wXd8-IdU", "RTG8kwE9z1E", "TDXOYlg9oC8",
        "TGI2gJjyvcs", "VOvo0-5eu1c", "dbSwTD9Olbs", "hSga-oBHHMw", "jv6ALueakbs",
        "kd5mX0TkYS4", "ltyDTyA5O_k", "sH9vdDYKes0", "yCNhDKZ3aOE",
    }

    eval_set = [
        r for r in records
        if r["category"] in ("audit_fixed", "audit_confirmed") and r["expected_agent"] != "unknown"
    ]
    assert len(eval_set) == 1191

    desc_wrong_count = 0
    newly_wrong_count = 0
    viper_19_recurred = []

    for rec in eval_set:
        # Before (legacy)
        b_cands = []
        from valorant_vod_db.dictionaries import match_dictionary
        tv, ta = match_dictionary(rec["title"], AGENT_ALIASES)
        if tv:
            b_cands.append({"value": tv, "confidence": "high", "evidence": f"title_match:{ta}", "stage": "baseline"})
        dv, da = match_dictionary(rec["description"], AGENT_ALIASES)
        if dv:
            b_cands.append({"value": dv, "confidence": "medium", "evidence": f"description_match:{da}", "stage": "baseline"})
        b_val, _, _, _, _ = fuse_field_candidates(b_cands, min_confirm_confidence="low")

        # After (v2.5)
        ch_txt = chapters_to_text(rec["chapters_json"])
        a_cands = _identify_field_from_texts(
            rec["title"], rec["description"], "", AGENT_ALIASES, chapters_text=ch_txt, is_agent=True
        )
        a_val, _, a_ev, _, _ = fuse_field_candidates(a_cands, min_confirm_confidence="medium")

        if rec["video_id"] in viper_19_ids and a_val == "Viper":
            viper_19_recurred.append(rec["video_id"])

        if a_val != "unknown" and a_val != rec["expected_agent"]:
            if a_ev.startswith("description_match:"):
                desc_wrong_count += 1
            if b_val == rec["expected_agent"]:
                newly_wrong_count += 1

    assert viper_19_recurred == [], f"Viper description_match recurred: {viper_19_recurred}"
    assert desc_wrong_count == 0
    assert newly_wrong_count == 0

    # Non-Valorant GTA 6 videos are excluded
    for rec in records:
        if rec["category"] == "non_valorant":
            excl, _ = detect_non_ranked_mode(rec["title"], rec["description"])
            assert excl is True


def test_update_py_applies_v25_rules(tmp_path: Path, monkeypatch):
    import importlib.util

    spec = importlib.util.spec_from_file_location("update", Path("update.py").resolve())
    assert spec is not None and spec.loader is not None
    update_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(update_mod)

    fake_fetched = [
        {
            "video_id": "gta_vid_1",
            "title": "IShowSpeed Tests GTA 6's INSANE NPC AI",
            "description": "Rockstar Games GTA 6 NPC test",
            "channel": "Pro Games Vault",
            "published_at": "2026-03-01",
            "url": "https://www.youtube.com/watch?v=gta_vid_1",
        },
        {
            "video_id": "viper_mouse_1",
            "title": "INSANE CLUTCH! - C9 OXY [NA] #MatchMVP",
            "description": "Oxy plays Chamber on Bind.\nMouse: Razer Viper Mini",
            "channel": "Radiant VODS",
            "published_at": "2026-03-01",
            "url": "https://www.youtube.com/watch?v=viper_mouse_1",
        },
        {
            "video_id": "multi_agent_1",
            "title": "When the Sova Main Plays Fade on Ascent - SEN brawk",
            "description": "Radiant ranked gameplay",
            "channel": "Valorant DAILY",
            "published_at": "2026-03-01",
            "url": "https://www.youtube.com/watch?v=multi_agent_1",
        },
    ]

    monkeypatch.setattr(update_mod, "collect_all", lambda **kwargs: fake_fetched)
    monkeypatch.setattr(
        update_mod,
        "_git_commit_and_push",
        lambda *args, **kwargs: {"committed": False, "pushed": False, "reason": "test"},
    )

    db_path = tmp_path / "vod.db"
    pending_path = tmp_path / "pending_vision.json"
    out_json = tmp_path / "site" / "data" / "videos.json"

    summary = update_mod.run_update(
        per_channel=1,
        db_path=db_path,
        sources_path=Path("sources.yaml"),
        patch_table_path=Path("patch_table.yaml"),
        player_handles_path=tmp_path / "nonexistent_handles.yaml",
        players_path=Path("players.yaml"),
        teams_path=Path("teams.yaml"),
        pending_vision_path=pending_path,
        out_json_path=out_json,
        no_push=True,
    )

    assert summary["unregistered"] == 2  # gta_vid_1 excluded
    assert summary["confirmed_new"] == 1
    assert summary["pending_new"] == 1

    exported = json.loads(out_json.read_text(encoding="utf-8"))
    exported_ids = {v["video_id"]: v for v in exported["videos"]}
    assert "gta_vid_1" not in exported_ids
    assert "viper_mouse_1" not in exported_ids
    assert exported_ids["multi_agent_1"]["agent"] == "Fade"

    pending = json.loads(pending_path.read_text(encoding="utf-8"))
    assert [p["video_id"] for p in pending] == ["viper_mouse_1"]
