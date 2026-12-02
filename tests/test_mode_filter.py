from valorant_vod_db.collector import detect_non_ranked_mode


def test_excludes_real_dm_and_tdm_titles():
    cases = [
        ("PRO AIM WARMUP! T1 TenZ Shows AIM | VALORANT Drift TDM #5", ""),
        ("EG DGZIN | 3x MVP DEATHMATCH (DM)  |VALORANT PRO POV", ""),
        ("Aspas Team Deathmatch warmup on Kasbah", ""),
        ("Meiy デスマッチでエイム練習！", ""),
        ("【VALORANT】チームデスマッチ（チーデス）で暴れる", ""),
        ("TenZ Piazza Warmup", ""),
        ("Ranked? No, District TDM warmup", ""),
    ]
    for title, desc in cases:
        excluded, reason = detect_non_ranked_mode(title, desc)
        assert excluded is True, f"Expected excluded for: {title}"
        assert reason, f"Expected non-empty reason for: {title}"


def test_excludes_dm_tdm_from_description_or_map():
    excluded, reason = detect_non_ranked_mode(
        "TenZ INSANE AIM WARMUP",
        "Playing some Deathmatch before ranked.",
    )
    assert excluded is True
    assert "description_keyword" in reason

    excluded_map, reason_map = detect_non_ranked_mode(
        "TenZ Warmup",
        "",
        map_name="Drift",
    )
    assert excluded_map is True
    assert reason_map == "tdm_map:Drift"


def test_does_not_false_positive_normal_ranked_videos():
    normal_cases = [
        ("OXY Jett Ascent 40 Kills Radiant Ranked", "Follow me on Twitter, DM me for coaching"),
        ("TenZ Clove Haven - INSANE ADMIN READS!", ""),
        ("From Diamond to Radiant in 24 Hours", ""),
        ("NEW HARBOR GLITCH ON ASCENT! (Radiant Ranked)", ""),
        ("Random Radiant Teammates Carry Me on Bind", ""),
        ("Playing with stick drift on Lotus", ""),
        ("THAT 6K ACE WAS RIDICULOUS! - GEN Dambi [APAC]", "Custom crosshair code in bio"),
    ]
    for title, desc in normal_cases:
        excluded, reason = detect_non_ranked_mode(title, desc)
        assert excluded is False, f"False positive for: {title} ({reason})"
