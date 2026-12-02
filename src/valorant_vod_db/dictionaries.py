"""Bilingual (EN/JA) dictionaries for Valorant agents, maps, and pro players."""

from __future__ import annotations

import re

# All 30 Valorant agents (as of Dec 2026) -> aliases (EN + JA)
AGENT_ALIASES: dict[str, list[str]] = {
    "Jett": ["jett", "ジェット"],
    "Reyna": ["reyna", "レイナ"],
    "Raze": ["raze", "レイズ"],
    "Phoenix": ["phoenix", "フェニックス"],
    "Yoru": ["yoru", "ヨル"],
    "Neon": ["neon", "ネオン"],
    "Iso": ["iso", "アイソ"],
    "Waylay": ["waylay", "ウェイレイ"],
    "Hush": ["hush", "ハッシュ"],
    "Sova": ["sova", "ソーヴァ"],
    "Breach": ["breach", "ブリーチ"],
    "Skye": ["skye", "スカイ"],
    "KAY/O": ["kay/o", "kayo", "kay-o", "ケイオー", "ケイ/オー"],
    "Fade": ["fade", "フェイド"],
    "Gekko": ["gekko", "ゲッコー"],
    "Tejo": ["tejo", "テホ"],
    "Brimstone": ["brimstone", "ブリムストーン"],
    "Omen": ["omen", "オーメン"],
    "Viper": ["viper", "ヴァイパー"],
    "Astra": ["astra", "アストラ"],
    "Harbor": ["harbor", "ハーバー"],
    "Clove": ["clove", "クローヴ"],
    "Miks": ["miks", "ミクス"],
    "Sage": ["sage", "セージ"],
    "Cypher": ["cypher", "サイファー"],
    "Killjoy": ["killjoy", "キルジョイ"],
    "Chamber": ["chamber", "チェンバー"],
    "Deadlock": ["deadlock", "デッドロック"],
    "Vyse": ["vyse", "ヴァイス"],
    "Veto": ["veto", "ヴェト"],
}

# All 13 standard 5v5 Valorant maps (as of Dec 2026) -> aliases (EN + JA)
MAP_ALIASES: dict[str, list[str]] = {
    "Ascent": ["ascent", "アセント"],
    "Bind": ["bind", "バインド"],
    "Haven": ["haven", "ヘイヴン", "ヘイブン"],
    "Split": ["split", "スプリット"],
    "Icebox": ["icebox", "アイスボックス"],
    "Breeze": ["breeze", "ブリーズ"],
    "Fracture": ["fracture", "フラクチャー"],
    "Pearl": ["pearl", "パール"],
    "Lotus": ["lotus", "ロータス"],
    "Sunset": ["sunset", "サンセット"],
    "Abyss": ["abyss", "アビス"],
    "Corrode": ["corrode", "コロード"],
    "Summit": ["summit", "サミット"],
}

# Notable VCT / Radiant pro players & streamers -> aliases
PLAYER_ALIASES: dict[str, list[str]] = {
    "TenZ": ["tenz", "テンズ"],
    "Aspas": ["aspas", "アパス"],
    "Demon1": ["demon1", "デーモン1"],
    "Oxy": ["oxy", "c9 oxy"],
    "Jinggg": ["jinggg", "ジング"],
    "f0rsakeN": ["f0rsaken", "forsaken", "フォーセイケン"],
    "something": ["something", "smth", "サムシング"],
    "Meiy": ["meiy", "メイ", "めい"],
    "Laz": ["laz", "ラズ"],
    "Dep": ["dep", "デップ"],
    "SugarZ3ro": ["sugarz3ro", "sugarzero", "シュガーゼロ"],
    "zekken": ["zekken", "ゼッケン"],
    "Primmie": ["primmie", "プリミー"],
    "Derke": ["derke", "デルケ"],
    "Alfajer": ["alfajer", "アルファジャー"],
    "Chronicle": ["chronicle", "クロニクル"],
    "Boaster": ["boaster", "ボースター"],
    "Sayf": ["sayf"],
    "Less": ["loud less", "vit less"],
    "yay": ["yay", "ヤイ"],
    "Cryo": ["cryo", "cryocells"],
    "Asuna": ["asuna", "アスナ"],
    "ZmjjKK": ["zmjjkk", "kangkang", "カンカン"],
    "Karon": ["karon", "カロン"],
    "t3xture": ["t3xture", "texture", "テクスチャー"],
    "MaKo": ["mako", "マコ"],
    "BuZz": ["buzz", "バズ"],
    "stax": ["stax", "スタックス"],
    "FNS": ["fns"],
    "s0m": ["s0m"],
    "tarik": ["tarik", "タリック"],
    "jawgemo": ["jawgemo"],
    "leaf": ["g2 leaf", "c9 leaf"],
    "trent": ["g2 trent"],
    "valyn": ["valyn"],
    "JonahP": ["jonahp"],
    "florescent": ["florescent"],
    "N4RRATE": ["n4rrate", "narrate"],
    "Zellsis": ["zellsis"],
    "johnqt": ["johnqt"],
    "keznit": ["keznit"],
    "benjyfishy": ["benjyfishy", "benjy"],
    "MiniBoo": ["miniboo"],
    "RieNs": ["riens"],
    "Wo0t": ["wo0t", "woot"],
    "Xross": ["xross", "ns xross"],
    "Ion": ["ion"],
    "strikerval": ["strikerval"],
    "Haeyoday": ["haeyoday"],
    "Dambi": ["dambi"],
    "Hyunmin": ["hyunmin"],
    "Munchkin": ["munchkin"],
    "Meteor": ["meteor"],
    "Zest": ["zest"],
    "Jing": ["prx jing"],
    "CGRS": ["cgrs"],
    "Invy": ["invy"],
    "Sscary": ["sscary"],
    "mindfreak": ["mindfreak"],
    "d4v41": ["d4v41", "davai"],
    "PatMen": ["patmen"],
    "Verno": ["verno"],
    "Reduxx": ["reduxx"],
    "mada": ["mada"],
    "brawk": ["brawk"],
    "skuba": ["skuba"],
    "sato": ["sato"],
    "lukxo": ["luk xo", "lukxo"],
    "cortezia": ["cortezia"],
    "artzin": ["artzin"],
    "keiko": ["keiko"],
    "kaajak": ["kaajak"],
    "crashies": ["crashies"],
    "Kamo": ["kamo"],
    "koalanoob": ["koalanoob"],
    "eeiu": ["eeiu"],
    "bang": ["sen bang", "100t bang"],
    "stellar": ["stellar"],
    "Subroza": ["subroza"],
    "Curry": ["sen curry", "curry"],
}


def _alias_matches(text: str, alias: str) -> bool:
    """Match an alias against text using ASCII word boundaries when applicable."""
    if not text or not alias:
        return False
    # For ASCII-only aliases, use word boundary matching so 'iso' doesn't match 'episode'
    if alias.isascii():
        pattern = r"(?<![a-z0-9])" + re.escape(alias.lower()) + r"(?![a-z0-9])"
        return bool(re.search(pattern, text.lower()))
    return alias.lower() in text.lower()


def match_dictionary(text: str, aliases_map: dict[str, list[str]]) -> tuple[str | None, str | None]:
    """Return (canonical_name, matched_alias) for the first match in text, or (None, None)."""
    for canonical, aliases in aliases_map.items():
        for alias in aliases:
            if _alias_matches(text, alias):
                return canonical, alias
    return None, None
