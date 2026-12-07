"""Regression and unit tests for v2.7 admin corrections, Ft guest-player fix, and map scrutiny."""

from __future__ import annotations

import importlib.util
import json
import sqlite3
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from valorant_vod_db.audit import apply_map_audit_fixes
from valorant_vod_db.cli import main as cli_main
from valorant_vod_db.corrections import (
    apply_corrections_to_db,
    load_corrections,
    upsert_correction_entry,
)
from valorant_vod_db.db import export_confirmed_videos, init_db, upsert_videos
from valorant_vod_db.dictionaries import load_players_dictionary, load_teams_dictionary
from valorant_vod_db.identifier import (
    apply_ft_player_fixes,
    apply_stage1_to_db,
    apply_v14_players_to_db,
    apply_vision_stages_to_db,
    audit_ft_player_misidentifications,
    identify_videos,
    match_player_aliases_text,
    match_player_v14_text,
    strip_guest_player_clauses,
)
from valorant_vod_db.map_scrutiny import (
    analyze_map_text_signals,
    apply_map_scrutiny_fixes,
    fetch_storyboard_safely_serial,
    run_map_scrutiny_batches,
)


def _sample_row(
    video_id: str = "vid00000001",
    title: str = "SEN TenZ Jett on Ascent",
    player: str = "TenZ",
    agent: str = "Jett",
    vmap: str = "Ascent",
    patch: str = "13.10",
) -> dict:
    return {
        "video_id": video_id,
        "url": f"https://www.youtube.com/watch?v={video_id}",
        "title": title,
        "channel": "TestChannel",
        "player": player,
        "agent": agent,
        "map": vmap,
        "patch": patch,
        "published_at": "2026-12-01",
        "thumbnail_url": f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg",
        "views": 1000,
        "start_sec": None,
        "description": "",
        "chapters_json": "[]",
        "confidence_json": json.dumps(
            {
                "agent": "high" if agent != "unknown" else "none",
                "map": "high" if vmap != "unknown" else "none",
                "player": "high" if player != "unknown" else "none",
                "patch": "medium",
            }
        ),
        "source_evidence": json.dumps(
            {
                "agent": f"title_match:{agent.lower()}" if agent != "unknown" else "no_match",
                "map": f"title_match:{vmap.lower()}" if vmap != "unknown" else "no_match",
                "player": f"title_match:{player.lower()}" if player != "unknown" else "no_match",
                "stages": {"agent": "baseline", "map": "baseline", "player": "baseline"},
            }
        ),
    }


def test_corrections_yaml_loading_validation_and_upsert(tmp_path: Path):
    corr_path = tmp_path / "corrections.yaml"
    assert load_corrections(corr_path) == {}

    corr_path.write_text("corrections: {}\n", encoding="utf-8")
    assert load_corrections(corr_path) == {}

    # Upsert 1-line flow entry with alias canonicalization (バインド -> Bind, ジェット -> Jett)
    upsert_correction_entry(
        corr_path,
        "abc12345678",
        {"map": "バインド", "agent": "ジェット", "player": "canezerra"},
        note="目視確認",
    )
    loaded = load_corrections(corr_path)
    assert loaded["abc12345678"]["fields"] == {
        "map": "Bind",
        "agent": "Jett",
        "player": "canezerra",
    }
    assert loaded["abc12345678"]["meta"]["note"] == "目視確認"

    # Invalid map raises ValueError
    with pytest.raises(ValueError, match="Unknown map"):
        upsert_correction_entry(corr_path, "abc12345678", {"map": "InvalidMapName"})

    # Unknown keys rejected
    bad_path = tmp_path / "bad.yaml"
    bad_path.write_text("corrections:\n  v1: { map: Bind, foo: bar }\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Unknown keys"):
        load_corrections(bad_path)


def test_admin_corrections_highest_priority_and_persistence_across_pipelines(
    tmp_path: Path, monkeypatch
):
    db_path = tmp_path / "vod.db"
    corr_path = tmp_path / "corrections.yaml"
    out_json = tmp_path / "site" / "data" / "videos.json"
    init_db(db_path)

    upsert_videos(
        db_path,
        [
            _sample_row("v_fix_map", title="TenZ Jett Ascent", player="TenZ", agent="Jett", vmap="Ascent"),
            _sample_row("v_unpub", title="Remove Me", player="TenZ", agent="Jett", vmap="Haven"),
            _sample_row("v_rescue", title="Missing Map", player="TenZ", agent="Jett", vmap="unknown"),
        ],
    )

    corr_path.write_text(
        "\n".join(
            [
                "corrections:",
                '  v_fix_map: { map: Bind, player: canezerra, note: "admin fixed" }',
                "  v_unpub: { map: unknown }",
                "  v_rescue: { map: Lotus }",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    # 1. export_confirmed_videos applies corrections with highest priority even before DB sync
    payload = export_confirmed_videos(db_path, out_json)
    by_id = {v["video_id"]: v for v in payload["videos"]}
    assert "v_unpub" not in by_id
    assert by_id["v_fix_map"]["map"] == "Bind"
    assert by_id["v_fix_map"]["player"] == "canezerra"
    assert by_id["v_rescue"]["map"] == "Lotus"

    # 2. Apply to DB and try overwriting via ALL re-identification / audit / daily update paths
    res = apply_corrections_to_db(db_path)
    assert res["applied_rows"] == 3

    # upsert_videos with conflicting values must NOT overwrite admin corrections
    upsert_videos(
        db_path,
        [_sample_row("v_fix_map", title="TenZ Jett Ascent", player="TenZ", agent="Jett", vmap="Ascent")],
    )

    # identify_videos must preserve admin corrections
    enriched = identify_videos(
        [
            {
                "video_id": "v_fix_map",
                "url": "https://www.youtube.com/watch?v=v_fix_map",
                "title": "SEN TenZ Jett on Ascent",
                "channel": "TestChannel",
                "published_at": "2026-12-01",
                "description": "TenZ plays Jett on Ascent",
            }
        ],
        patch_table_path=Path("patch_table.yaml"),
        use_ocr=False,
        corrections_path=corr_path,
    )
    assert enriched[0]["map"] == "Bind"
    assert enriched[0]["player"] == "canezerra"

    # apply_v14_players_to_db must NOT overwrite or mark conflict on admin-locked player
    v14_res = apply_v14_players_to_db(db_path, raw_cache_path=tmp_path / "no_raw.json")
    assert v14_res["overwrites"] == []

    # apply_stage1_to_db must preserve admin corrections
    monkeypatch.setattr(
        "valorant_vod_db.storyboard.prepare_storyboard_frames",
        lambda *a, **kw: ([], "skipped_test"),
    )
    apply_stage1_to_db(
        db_path,
        raw_cache_path=tmp_path / "no_raw.json",
        player_handles_path=tmp_path / "handles.yaml",
        pending_vision_path=tmp_path / "pending.json",
        thumbs_dir=tmp_path / "thumbs",
        storyboards_dir=tmp_path / "sbs",
    )

    # apply_vision_stages_to_db, apply_map_audit_fixes, apply_map_scrutiny_fixes, apply_ft_player_fixes
    apply_vision_stages_to_db(
        db_path,
        {"v_fix_map": {"map": {"value": "Haven", "confidence": "high", "evidence": "stage2:test"}}},
    )
    apply_map_audit_fixes(
        db_path,
        [{"video_id": "v_fix_map", "new_map": "Split", "reason": "test", "image_type": "thumbnail"}],
    )
    apply_map_scrutiny_fixes(
        db_path,
        [{"video_id": "v_fix_map", "new_map": "Pearl", "method": "test", "reason": "test"}],
    )
    apply_ft_player_fixes(
        db_path,
        [{"video_id": "v_fix_map", "new_player": "TenZ", "reason": "test"}],
    )

    # update.run_update() daily update equivalent
    spec = importlib.util.spec_from_file_location("update", Path("update.py").resolve())
    assert spec is not None and spec.loader is not None
    update_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(update_mod)

    monkeypatch.setattr(
        update_mod,
        "collect_all",
        lambda **kw: [
            {
                "video_id": "v_fix_map",
                "url": "https://www.youtube.com/watch?v=v_fix_map",
                "title": "SEN TenZ Jett on Ascent",
                "description": "TenZ plays Jett on Ascent",
                "channel": "TestChannel",
                "published_at": "2026-12-01",
                "thumbnail_url": "",
                "views": 1000,
            }
        ],
    )
    monkeypatch.setattr(
        update_mod,
        "_git_commit_and_push",
        lambda *a, **kw: {"committed": False, "pushed": False, "reason": "test"},
    )
    summary = update_mod.run_update(
        per_channel=1,
        db_path=db_path,
        sources_path=Path("sources.yaml"),
        patch_table_path=Path("patch_table.yaml"),
        player_handles_path=tmp_path / "no_handles.yaml",
        players_path=Path("players.yaml"),
        teams_path=Path("teams.yaml"),
        pending_vision_path=tmp_path / "pending.json",
        out_json_path=out_json,
        corrections_path=corr_path,
        no_push=True,
    )
    assert summary["published_total"] == 2

    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            "SELECT map, player, source_evidence FROM videos WHERE video_id='v_fix_map'"
        ).fetchone()
    assert row[0] == "Bind"
    assert row[1] == "canezerra"
    ev = json.loads(row[2])
    assert ev["stages"]["map"] == "admin"
    assert ev["stages"]["player"] == "admin"

    # CLI `correct` command end-to-end
    rc = cli_main(
        [
            "--db",
            str(db_path),
            "correct",
            "v_fix_map",
            "--map",
            "Sunset",
            "--note",
            "cli test",
            "--out",
            str(out_json),
        ]
    )
    assert rc == 0
    exported_after = json.loads(out_json.read_text(encoding="utf-8"))
    by_id_after = {v["video_id"]: v for v in exported_after["videos"]}
    assert by_id_after["v_fix_map"]["map"] == "Sunset"


def test_ft_guest_player_regression_real_titles_and_variants():
    pl = load_players_dictionary(Path("players.yaml"))["lookup"]
    tl = load_teams_dictionary(Path("teams.yaml"))["lookup"]

    # All 12 real misidentified cases from vod.db must identify the POV player, NEVER the guest
    real_cases = [
        ("55 BOMBS TOGETHER! - SEN Canezerra ft. SEN Oxy [NA] #MatchMVP", "canezerra", "Oxy"),
        ("SEN brawk Sova🏹 Champs MVPs Duo POV! ft. Demon1", "brawk", "Demon1"),
        ("SEN canezerra MVP Jett🔪 Radiant Aim POV! ft. brawk", "canezerra", "brawk"),
        ("EG DERREK RAZE RADIANT GAMEPLAY IN SPLIT W/ EG JAWGEMO [FULL VOD]", "Derrek", "jawgemo"),
        ("HIS SKYE IS DIFFERENT 😤 SEN Canezerra Takes Over Against Eggster on Abyss | Ft. Oxy", "canezerra", "Oxy"),
        ("Florescent ft. Yay BROKE Sunset - [NA] #MatchMVP", "florescent", "yay"),
        ("ENVY Xeppaa Protocol Phoenix🔥 Summit VOD! ft. v1c, icy and Derrek vs. canezerra and OXY", "Xeppaa", "Oxy"),
        ("SEN johnqt MVP Chamber🔫 Operator Agent VOD! ft. OXY vs. N4RRATE", "johnqt", "Oxy"),
        ("KC N4RRATE Reaver Chamber🔫 Abyss VOD! ft. tarik vs. Governor, ethos and ShahZaM", "N4RRATE", "tarik"),
        ("KC N4RRATE Yoru🌀 Ninja Aim POV! ft. tarik", "N4RRATE", "tarik"),
        ("SEN canezerra Waylay⏱ Lotus POV! ft. OXY vs. zekken", "canezerra", "Oxy"),
        ("KC N4RRATE Assassin Aim Yoru🌀 Bind MVP VOD! ft. tarik", "N4RRATE", "tarik"),
    ]
    for title, expected_pov, forbidden_guest in real_cases:
        enriched = identify_videos(
            [
                {
                    "video_id": "ft_test",
                    "url": "https://www.youtube.com/watch?v=ft_test",
                    "title": title,
                    "description": "",
                    "channel": "TestCh",
                    "published_at": "2026-12-01",
                }
            ],
            patch_table_path=Path("patch_table.yaml"),
            use_ocr=False,
        )
        got = enriched[0]["player"]
        assert got.lower() == expected_pov.lower(), f"Title {title!r}: expected {expected_pov}, got {got}"
        assert got.lower() != forbidden_guest.lower()

    # Additional ft/feat/featuring/with variants
    variant_cases = [
        ("Crazy Duo FT. TenZ - SEN Oxy [NA]", "OXY"),
        ("Crazy Duo feat. TenZ - SEN Oxy [NA]", "OXY"),
        ("Crazy Duo featuring TenZ - SEN Oxy [NA]", "OXY"),
        ("SEN OXY's INSANE NEON! 25 Kills with Canezerra | VALORANT Corrode Ranked", "OXY"),
        ("TH Benjyfishy - DUO CARRY WITH NAVI HIRO! [JETT PRO POV/VOD ABYSS]", "benjyfishy"),
        ("Demon1 Took Over a Lobby With Aspas, florescent & NRG mada! - Demon1 [NA]", "Demon1"),
        ("PRX f0rsakeN's Raze 23 FRAGS & MVP ft. loopy(Primmie?) | SUNSET Ranked VOD", "f0rsakeN"),
    ]
    for title, expected_pov in variant_cases:
        cands = match_player_v14_text(title, pl, tl, source="title")
        alias_val, _ = match_player_aliases_text(title, pl, tl)
        got = cands[0]["value"] if cands else alias_val
        assert got and got.lower() == expected_pov.lower(), f"Variant {title!r}: expected {expected_pov}, got {got}"


def test_ft_stripping_does_not_cut_general_english_with_or_feature():
    pl = load_players_dictionary(Path("players.yaml"))["lookup"]
    tl = load_teams_dictionary(Path("teams.yaml"))["lookup"]

    safe_titles = [
        ("42 WITH NO OVERTIME! - florescent [NA] #MatchMVP", "florescent"),
        ("100% KAST with Fade! - nikku [APAC] #MatchMVP", "nikku"),
        ("🔥 19 KILLS With CLOVE — OXY Dominates Ascent 🔥 Valorant VOD", "OXY"),
        ("CRACKED WITH OP - DFM Meiy [APAC] #matchmvp", "Meiy"),
        ("SEN Signed with him to REPALCE TenZ - SEN Reduxx | Insane Cove Ranked Sunset VOD", "Reduxx"),
        ("New Feature Update! - SEN TenZ [NA]", "TenZ"),
        ("10 ft Jump Peek! - SEN TenZ [NA]", "TenZ"),
    ]
    for title, expected in safe_titles:
        stripped = strip_guest_player_clauses(title, pl, tl)
        assert expected.lower() in stripped.lower(), f"Unexpectedly stripped {expected} from {title!r} -> {stripped!r}"
        cands = match_player_v14_text(title, pl, tl, source="title")
        assert cands and cands[0]["value"].lower() == expected.lower()


def test_audit_ft_player_misidentifications_and_apply(tmp_path: Path):
    db_path = tmp_path / "ft.db"
    init_db(db_path)
    upsert_videos(
        db_path,
        [
            _sample_row(
                "ft_bad_1",
                title="55 BOMBS TOGETHER! - SEN Canezerra ft. SEN Oxy [NA] #MatchMVP",
                player="Oxy",
                agent="Phoenix",
                vmap="Corrode",
            ),
            _sample_row(
                "ft_ok_1",
                title="SEN brawk Sova Abyss POV! ft. canezerra",
                player="brawk",
                agent="Sova",
                vmap="Abyss",
            ),
        ],
    )
    audit = audit_ft_player_misidentifications(db_path)
    assert audit["suspect_ft_derived_count"] == 1
    assert audit["confirmed_fixes_count"] == 1
    assert audit["confirmed_fixes"][0]["video_id"] == "ft_bad_1"
    assert audit["confirmed_fixes"][0]["new_player"] == "canezerra"

    applied = apply_ft_player_fixes(db_path, audit["confirmed_fixes"])
    assert applied == 1
    with sqlite3.connect(db_path) as conn:
        row = conn.execute("SELECT player, source_evidence FROM videos WHERE video_id='ft_bad_1'").fetchone()
    assert row[0] == "canezerra"
    assert "ft_fix_v2_7:" in row[1]


def test_map_scrutiny_signals_resumable_batches_and_antibot_abort(tmp_path: Path):
    # 1. Text signals: accent-folded Lotus, SEO spam, hashtag-only
    sig_lotus = analyze_map_text_signals(
        {
            "title": "SATO ESTÁ ABSURDO DE CHAMBER NA LOTÚS!",
            "description": "",
            "chapters_json": "[]",
            "map": "unknown",
            "source_evidence": json.dumps({"map": "no_match"}),
        }
    )
    assert sig_lotus["accent_folded_title_map"] == "Lotus"

    sig_spam = analyze_map_text_signals(
        {
            "title": "KRÜ BENG CHAMBER",
            "description": "Valorant Ascent Bind Haven Split Icebox Pearl Lotus",
            "chapters_json": "[]",
            "map": "Ascent",
            "source_evidence": json.dumps({"map": "description_match:ascent"}),
        }
    )
    assert sig_spam["is_desc_seo_spam"] is True

    sig_hash = analyze_map_text_signals(
        {
            "title": "INTIMIDATING! - Florescent",
            "description": "Mouse: Razer Viper\n#valorant #corrode #clove",
            "chapters_json": "[]",
            "map": "Corrode",
            "source_evidence": json.dumps({"map": "description_match:corrode"}),
        }
    )
    assert sig_hash["is_desc_hashtag_only"] is True

    # 2. Resumable batch scrutiny
    db_path = tmp_path / "scrutiny.db"
    init_db(db_path)
    upsert_videos(
        db_path,
        [
            _sample_row("u_lotus", title="SATO NA LOTÚS!", player="sato", agent="Chamber", vmap="unknown"),
            _sample_row("u_spam", title="BENG", player="Beng", agent="Chamber", vmap="Ascent"),
        ],
    )
    out_dir = tmp_path / "scrutiny_out"
    state1 = run_map_scrutiny_batches(
        db_path=db_path,
        v26_dir=tmp_path / "no_v26",
        out_dir=out_dir,
        thumbs_dir=tmp_path / "thumbs",
        storyboards_dir=tmp_path / "sbs",
        batch_size=1,
        resume=True,
    )
    assert state1["total_targets"] == 1
    assert state1["newly_processed_count"] == 1
    assert (out_dir / "batch_00.json").exists()
    assert (out_dir / "review_list.md").exists()

    state2 = run_map_scrutiny_batches(
        db_path=db_path,
        v26_dir=tmp_path / "no_v26",
        out_dir=out_dir,
        thumbs_dir=tmp_path / "thumbs",
        storyboards_dir=tmp_path / "sbs",
        batch_size=1,
        resume=True,
    )
    assert state2["reused_count"] == 1
    assert state2["newly_processed_count"] == 0

    # 3. Anti-bot abort guard: must abort on first 429 / Sign in to confirm you're not a bot
    mock_fetcher = MagicMock(
        side_effect=[
            ([], "storyboard_unavailable:Sign in to confirm you're not a bot"),
            (["should_not_be_called.jpg"], "ok"),
        ]
    )
    fetch_res = fetch_storyboard_safely_serial(
        ["vid1", "vid2", "vid3"],
        tmp_path / "sbs",
        sleep_range=(0.0, 0.0),
        fetcher=mock_fetcher,
        sleep_fn=lambda _: None,
    )
    assert fetch_res["aborted_on_antibot"] is True
    assert mock_fetcher.call_count == 1
