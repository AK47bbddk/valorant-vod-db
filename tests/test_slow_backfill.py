"""Tests for resumable, rate-limit-aware slow backfill."""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import yaml

from valorant_vod_db.db import init_db, upsert_videos
from valorant_vod_db.slow_backfill import (
    JST,
    build_candidate_queue,
    is_rate_limit_or_antibot,
    run_slow_backfill,
)


def _write_minimal_configs(tmp_path: Path) -> dict[str, Path]:
    sources = {
        "channels": [
            {"id": "ch1", "name": "Channel One", "url": "https://www.youtube.com/@ch1/videos", "rank_tier": "Radiant"},
            {"id": "ch2", "name": "Channel Two", "url": "https://www.youtube.com/@ch2/videos", "rank_tier": "Immortal+"},
        ]
    }
    sources_path = tmp_path / "sources.yaml"
    sources_path.write_text(yaml.safe_dump(sources), encoding="utf-8")

    patch_table = {"patches": [{"patch": "13.11", "release_date": "2026-11-01"}]}
    patch_path = tmp_path / "patch_table.yaml"
    patch_path.write_text(yaml.safe_dump(patch_table), encoding="utf-8")

    players_path = tmp_path / "players.yaml"
    players_path.write_text(yaml.safe_dump({"players": [{"name": "Aspas", "aliases": ["aspas"]}]}), encoding="utf-8")

    teams_path = tmp_path / "teams.yaml"
    teams_path.write_text(yaml.safe_dump({"teams": []}), encoding="utf-8")

    handles_path = tmp_path / "player_handles.yaml"
    handles_path.write_text(yaml.safe_dump({"handles": {}}), encoding="utf-8")

    return {
        "sources": sources_path,
        "patch": patch_path,
        "players": players_path,
        "teams": teams_path,
        "handles": handles_path,
    }


def _make_raw_video(vid: str, title: str = "Aspas Jett on Haven") -> dict[str, Any]:
    return {
        "video_id": vid,
        "url": f"https://www.youtube.com/watch?v={vid}",
        "title": title,
        "description": "",
        "duration": 1800,
        "chapters": [],
        "channel": "Channel One",
        "channel_id": "ch1",
        "channel_rank_tier": "Radiant",
        "channel_fixed_player": None,
        "published_at": "2026-12-01",
        "thumbnail_url": f"https://i.ytimg.com/vi/{vid}/maxresdefault.jpg",
        "views": 100,
    }


def test_is_rate_limit_or_antibot() -> None:
    assert is_rate_limit_or_antibot("HTTP Error 429: Too Many Requests")
    assert is_rate_limit_or_antibot("ERROR: [youtube] xyz: Sign in to confirm you're not a bot.")
    assert not is_rate_limit_or_antibot("ERROR: Private video. Sign in if you've been granted access")


def test_build_candidate_queue_excludes_existing_and_resumes(tmp_path: Path) -> None:
    cfg = _write_minimal_configs(tmp_path)
    db_path = tmp_path / "vod.db"
    init_db(db_path)
    upsert_videos(
        db_path,
        [
            {
                "video_id": "v_exist_split#m1",
                "url": "https://www.youtube.com/watch?v=v_exist_split&t=10s",
                "title": "Existing split",
                "channel": "Channel One",
                "player": "Aspas",
                "agent": "Jett",
                "map": "Haven",
                "patch": "13.11",
                "published_at": "2026-12-01",
                "thumbnail_url": "",
                "views": 10,
                "confidence_json": "{}",
                "source_evidence": "{}",
            }
        ],
    )
    queue_path = tmp_path / "queue.json"
    sleeps: list[float] = []

    def fake_scanner(ch: dict[str, Any], limit: int = 100) -> tuple[list[dict[str, Any]], bool, str]:
        if ch["id"] == "ch1":
            return (
                [
                    {"video_id": "v_exist_split", "channel": ch["name"], "channel_id": "ch1", "title": "old", "url": "u0", "status": "pending", "attempts": 0, "failure_reason": ""},
                    {"video_id": "v_new_1", "channel": ch["name"], "channel_id": "ch1", "title": "new1", "url": "u1", "status": "pending", "attempts": 0, "failure_reason": ""},
                ],
                False,
                "",
            )
        return (
            [
                {"video_id": "v_new_2", "channel": ch["name"], "channel_id": "ch2", "title": "new2", "url": "u2", "status": "pending", "attempts": 0, "failure_reason": ""},
            ],
            False,
            "",
        )

    summary = build_candidate_queue(
        sources_path=cfg["sources"],
        db_path=db_path,
        queue_path=queue_path,
        sleep_fn=sleeps.append,
        rng=lambda a, b: a,
        scanner=fake_scanner,
    )
    assert summary["channels_scanned"] == 2
    assert summary["candidates_total"] == 2
    q = json.loads(queue_path.read_text(encoding="utf-8"))
    assert [c["video_id"] for c in q["candidates"]] == ["v_new_1", "v_new_2"]
    assert sleeps == [2.0]

    # Resume should not re-scan already scanned channels
    called: list[str] = []

    def fail_if_called(ch: dict[str, Any], limit: int = 100) -> tuple[list[dict[str, Any]], bool, str]:
        called.append(ch["id"])
        return [], False, ""

    summary2 = build_candidate_queue(
        sources_path=cfg["sources"],
        db_path=db_path,
        queue_path=queue_path,
        scanner=fail_if_called,
    )
    assert called == []
    assert summary2["candidates_total"] == 2


def test_run_slow_backfill_batch_save_and_target_stop(tmp_path: Path) -> None:
    cfg = _write_minimal_configs(tmp_path)
    db_path = tmp_path / "vod.db"
    out_json = tmp_path / "site" / "data" / "videos.json"
    queue_path = tmp_path / "queue.json"
    state_path = tmp_path / "state.json"

    queue_path.write_text(
        json.dumps(
            {
                "candidates": [
                    {"video_id": "v1", "channel": "Channel One", "channel_id": "ch1", "title": "Aspas Jett Haven", "url": "u1", "status": "pending", "attempts": 0, "failure_reason": ""},
                    {"video_id": "v2", "channel": "Channel One", "channel_id": "ch1", "title": "Aspas Raze Bind", "url": "u2", "status": "pending", "attempts": 0, "failure_reason": ""},
                    {"video_id": "v3", "channel": "Channel One", "channel_id": "ch1", "title": "Aspas Omen Ascent", "url": "u3", "status": "pending", "attempts": 0, "failure_reason": ""},
                ]
            }
        ),
        encoding="utf-8",
    )

    fetched_ids: list[str] = []

    def fake_fetcher(cand: dict[str, Any]) -> tuple[dict[str, Any] | None, bool, str]:
        fetched_ids.append(cand["video_id"])
        return _make_raw_video(cand["video_id"], cand["title"]), False, ""

    sleeps: list[float] = []
    state = run_slow_backfill(
        queue_path=queue_path,
        state_path=state_path,
        db_path=db_path,
        out_json_path=out_json,
        patch_table_path=cfg["patch"],
        player_handles_path=cfg["handles"],
        players_path=cfg["players"],
        teams_path=cfg["teams"],
        batch_size=2,
        target_confirmed=2,
        fetcher=fake_fetcher,
        sleep_fn=sleeps.append,
        rng=lambda a, b: 5.0,
    )
    assert state["stopped_reason"] == "target_reached"
    assert state["public_total"] == 2
    assert state["batches_completed"] == 1
    assert fetched_ids == ["v1", "v2"]
    assert sleeps == [5.0, 5.0]


def test_run_slow_backfill_429_backoff_and_third_hit_stop(tmp_path: Path) -> None:
    cfg = _write_minimal_configs(tmp_path)
    db_path = tmp_path / "vod.db"
    out_json = tmp_path / "site" / "data" / "videos.json"
    queue_path = tmp_path / "queue.json"
    state_path = tmp_path / "state.json"

    queue_path.write_text(
        json.dumps(
            {
                "candidates": [
                    {"video_id": "v1", "channel": "Channel One", "channel_id": "ch1", "title": "Aspas Jett Haven", "url": "u1", "status": "pending", "attempts": 0, "failure_reason": ""},
                    {"video_id": "v2", "channel": "Channel One", "channel_id": "ch1", "title": "Aspas Raze Bind", "url": "u2", "status": "pending", "attempts": 0, "failure_reason": ""},
                ]
            }
        ),
        encoding="utf-8",
    )

    call_count = 0

    def fake_fetcher(cand: dict[str, Any]) -> tuple[dict[str, Any] | None, bool, str]:
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            return _make_raw_video("v1", cand["title"]), False, ""
        return None, True, "HTTP Error 429: Too Many Requests"

    sleeps: list[float] = []
    base_time = datetime(2026, 12, 3, 12, 0, tzinfo=JST)
    state = run_slow_backfill(
        queue_path=queue_path,
        state_path=state_path,
        db_path=db_path,
        out_json_path=out_json,
        patch_table_path=cfg["patch"],
        player_handles_path=cfg["handles"],
        players_path=cfg["players"],
        teams_path=cfg["teams"],
        batch_size=50,
        target_confirmed=1000,
        deadline=base_time + timedelta(hours=4),
        fetcher=fake_fetcher,
        sleep_fn=sleeps.append,
        rng=lambda a, b: a,
        now_fn=lambda: base_time,
    )
    assert state["rate_limit_hits"] == 3
    assert state["stopped_reason"] == "rate_limit_max_hits"
    assert state["public_total"] == 1
    # Initial 5s (v1), 5s (v2 hit #1), 600s backoff, 20s retry (hit #2), 1200s backoff, 45s retry (hit #3)
    assert sleeps == [5.0, 5.0, 600.0, 20.0, 1200.0, 45.0]
