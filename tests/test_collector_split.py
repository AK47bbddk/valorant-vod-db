from valorant_vod_db.collector import split_multi_match_video


def test_split_multi_match_with_chapters():
    video = {
        "video_id": "abc123",
        "url": "https://www.youtube.com/watch?v=abc123",
        "title": "TenZ Full Stream 2 Games",
        "description": "Ranked games",
        "duration": 3600,
        "chapters": [
            {"start_time": 0, "end_time": 1800, "title": "Game 1 - Ascent Jett"},
            {"start_time": 1800, "end_time": 3600, "title": "Game 2 - Haven Reyna"},
        ],
    }
    res = split_multi_match_video(video)
    assert len(res) == 2
    assert res[0]["video_id"] == "abc123#m1"
    assert res[0]["start_sec"] == 0
    assert res[0]["url"] == "https://www.youtube.com/watch?v=abc123&t=0s"
    assert "chapters:Game 1 - Ascent Jett(t=0s)" in res[0]["split_evidence"]

    assert res[1]["video_id"] == "abc123#m2"
    assert res[1]["start_sec"] == 1800
    assert res[1]["url"] == "https://www.youtube.com/watch?v=abc123&t=1800s"


def test_split_multi_match_with_description_timestamps():
    video = {
        "video_id": "xyz789",
        "url": "https://www.youtube.com/watch?v=xyz789",
        "title": "Aspas Ranked VOD",
        "description": "0:00 Game 1 Split\n28:30 Game 2 Bind\n",
        "duration": 3400,
        "chapters": [],
    }
    res = split_multi_match_video(video)
    assert len(res) == 2
    assert res[0]["start_sec"] == 0
    assert res[0]["url"] == "https://www.youtube.com/watch?v=xyz789&t=0s"
    assert res[1]["start_sec"] == 1710
    assert res[1]["url"] == "https://www.youtube.com/watch?v=xyz789&t=1710s"
    assert "description_timestamps:" in res[1]["split_evidence"]


def test_no_split_on_round_chapters_or_missing_timestamps():
    # Round chapters within a single match must NOT split
    single_match = {
        "video_id": "single1",
        "url": "https://www.youtube.com/watch?v=single1",
        "title": "OXY Jett Ascent",
        "description": "",
        "duration": 1500,
        "chapters": [
            {"start_time": 0, "end_time": 120, "title": "Intro"},
            {"start_time": 120, "end_time": 240, "title": "Round 1"},
            {"start_time": 240, "end_time": 400, "title": "Round 2"},
        ],
    }
    res1 = split_multi_match_video(single_match)
    assert len(res1) == 1
    assert res1[0]["start_sec"] is None
    assert "multi_match_note" not in res1[0]

    # Long multi-match VOD without timestamps -> keep 1 entry and flag evidence
    long_vod = {
        "video_id": "long1",
        "url": "https://www.youtube.com/watch?v=long1",
        "title": "Full Stream 2 Games",
        "description": "No timestamps here",
        "duration": 4200,
        "chapters": [],
    }
    res2 = split_multi_match_video(long_vod)
    assert len(res2) == 1
    assert res2[0]["start_sec"] is None
    assert "複数試合の可能性あり" in res2[0]["multi_match_note"]
