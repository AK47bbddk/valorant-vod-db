from pathlib import Path

from valorant_vod_db.dictionaries import (
    AGENT_ALIASES,
    MAP_ALIASES,
    PLAYER_ALIASES,
    load_players_dictionary,
    load_teams_dictionary,
    match_dictionary,
)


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


def test_v14_players_and_teams_yaml_loaded_with_required_entries():
    p_dict = load_players_dictionary(Path("players.yaml"))
    t_dict = load_teams_dictionary(Path("teams.yaml"))
    assert len(p_dict["entries"]) == 395
    assert len(t_dict["entries"]) == 65

    required_players = [
        "marved", "tenz", "dgzin", "jamppi", "ruxic", "xdll", "derrek",
        "eggster", "zander", "hals", "comeback", "kabzi", "nikku",
        "hiro", "qck", "batujnax", "nightz1x",
    ]
    for rp in required_players:
        assert rp in p_dict["lookup"], f"Missing required player: {rp}"

    required_teams = ["m8", "mrg", "c9", "fnc", "bbl", "loud", "sen", "eg", "fennel", "s2g"]
    for rt in required_teams:
        assert rt in t_dict["lookup"], f"Missing required team: {rt}"
