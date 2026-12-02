from valorant_vod_db.dictionaries import AGENT_ALIASES, MAP_ALIASES, PLAYER_ALIASES, match_dictionary


def test_agent_match_en_and_ja():
    assert match_dictionary("TenZ JETT Radiant Ascent", AGENT_ALIASES)[0] == "Jett"
    assert match_dictionary("最強レイナで45キル", AGENT_ALIASES)[0] == "Reyna"
    assert match_dictionary("OXY HUSH Summit Domination", AGENT_ALIASES)[0] == "Hush"


def test_agent_word_boundary_prevents_false_positive():
    # 'iso' should not match inside 'Episode'
    assert match_dictionary("Episode 9 Act 1 Highlights", AGENT_ALIASES)[0] is None
    assert match_dictionary("Iso Gameplay on Sunset", AGENT_ALIASES)[0] == "Iso"


def test_map_match_en_and_ja():
    assert match_dictionary("PRO POV - Bind", MAP_ALIASES)[0] == "Bind"
    assert match_dictionary("アセントで無双するMeiy", MAP_ALIASES)[0] == "Ascent"
    assert match_dictionary("Rank #2 on Summit", MAP_ALIASES)[0] == "Summit"


def test_player_match():
    assert match_dictionary("DFM Meiy [APAC] #MatchMVP", PLAYER_ALIASES)[0] == "Meiy"
    assert match_dictionary("DEMON1 OMEN Radiant", PLAYER_ALIASES)[0] == "Demon1"
