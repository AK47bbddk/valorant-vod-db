"""CLI entry point for Valorant Ranked VOD Search DB."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from valorant_vod_db.collector import collect_all
from valorant_vod_db.corrections import (
    apply_corrections_to_db,
    resolve_corrections_path,
    upsert_correction_entry,
)
from valorant_vod_db.db import compute_stats, export_confirmed_videos, search_videos, upsert_videos
from valorant_vod_db.identifier import apply_stage1_to_db, identify_videos
from valorant_vod_db.map_scrutiny import run_map_scrutiny_batches
from valorant_vod_db.web import run_server


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="vod-db",
        description="Valorant Immortal+ Ranked VOD Search DB (v1)",
    )
    parser.add_argument("--db", type=Path, default=Path("vod.db"), help="Path to SQLite DB")

    sub = parser.add_subparsers(dest="command", required=True)

    # collect
    p_collect = sub.add_parser("collect", help="Collect metadata, identify fields, and update DB")
    p_collect.add_argument("--sources", type=Path, default=Path("sources.yaml"))
    p_collect.add_argument("--patch-table", type=Path, default=Path("patch_table.yaml"))
    p_collect.add_argument("--thumbs-dir", type=Path, default=Path("thumbnails"))
    p_collect.add_argument("--pending-vision", type=Path, default=Path("pending_vision.json"))
    p_collect.add_argument("--per-channel", type=int, default=10)
    p_collect.add_argument("--no-ocr", action="store_true", help="Disable local thumbnail OCR")

    # search
    p_search = sub.add_parser("search", help="Search VODs in SQLite DB")
    p_search.add_argument("--agent", type=str, default=None)
    p_search.add_argument("--map", dest="map_name", type=str, default=None)
    p_search.add_argument("--patch", type=str, default=None)
    p_search.add_argument("--player", type=str, default=None)
    p_search.add_argument("--query", type=str, default=None)
    p_search.add_argument("--limit", type=int, default=20)
    p_search.add_argument("--json", action="store_true", help="Output results as JSON")

    # stats
    p_stats = sub.add_parser("stats", help="Print identification success rates and agent counts")
    p_stats.add_argument("--json", action="store_true", help="Output stats as JSON")

    # serve
    p_serve = sub.add_parser("serve", help="Start local Web UI server")
    p_serve.add_argument("--host", type=str, default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=8765)

    # identify-stage1
    p_s1 = sub.add_parser("identify-stage1", help="Run Stage 1 text expansion and prepare assets")
    p_s1.add_argument("--raw-cache", type=Path, default=Path("raw_videos.json"))
    p_s1.add_argument("--player-handles", type=Path, default=Path("player_handles.yaml"))
    p_s1.add_argument("--pending-vision", type=Path, default=Path("pending_vision.json"))
    p_s1.add_argument("--thumbs-dir", type=Path, default=Path("thumbnails"))
    p_s1.add_argument("--storyboards-dir", type=Path, default=Path("storyboards"))

    # export-site
    p_export = sub.add_parser("export-site", help="Export confirmed VODs to static site JSON")
    p_export.add_argument("--out", type=Path, default=Path("site/data/videos.json"))
    p_export.add_argument("--corrections", type=Path, default=None)

    # apply-corrections
    p_apply_corr = sub.add_parser(
        "apply-corrections",
        help="Sync corrections.yaml entries into vod.db",
    )
    p_apply_corr.add_argument("--corrections", type=Path, default=None)

    # correct
    p_correct = sub.add_parser(
        "correct",
        help="Add/update an admin correction in corrections.yaml and apply to DB + site JSON",
    )
    p_correct.add_argument("video_id", type=str, help="Target YouTube video_id (or base#mN)")
    p_correct.add_argument("--map", dest="map_name", type=str, default=None)
    p_correct.add_argument("--agent", type=str, default=None)
    p_correct.add_argument("--player", type=str, default=None)
    p_correct.add_argument("--patch", type=str, default=None)
    p_correct.add_argument("--note", type=str, default=None)
    p_correct.add_argument("--corrections", type=Path, default=None)
    p_correct.add_argument("--out", type=Path, default=Path("site/data/videos.json"))
    p_correct.add_argument("--no-export", action="store_true")

    # scrutinize-maps
    p_scrutiny = sub.add_parser(
        "scrutinize-maps",
        help="Run resumable batch map scrutiny over remaining unconfirmed/review targets",
    )
    p_scrutiny.add_argument("--v26-dir", type=Path, default=Path("audit_progress/v2_6_map"))
    p_scrutiny.add_argument("--out-dir", type=Path, default=Path("audit_progress/v2_7_map_scrutiny"))
    p_scrutiny.add_argument("--thumbs-dir", type=Path, default=Path("thumbnails"))
    p_scrutiny.add_argument("--storyboards-dir", type=Path, default=Path("storyboards"))
    p_scrutiny.add_argument("--batch-size", type=int, default=50)
    p_scrutiny.add_argument("--no-resume", action="store_true")
    p_scrutiny.add_argument(
        "--fetch-storyboards",
        action="store_true",
        help="Enable slow serial storyboard fetching with immediate anti-bot abort",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    # Ensure UTF-8 output on Windows consoles
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "collect":
        raw_videos = collect_all(
            sources_path=args.sources,
            thumb_dir=args.thumbs_dir,
            per_channel=args.per_channel,
        )
        print(f"Collected {len(raw_videos)} unique videos from {args.sources}.")
        enriched = identify_videos(
            raw_videos,
            patch_table_path=args.patch_table,
            pending_vision_path=args.pending_vision,
            use_ocr=not args.no_ocr,
        )
        count = upsert_videos(args.db, enriched)
        print(f"Upserted {count} videos into {args.db}.")
        if args.pending_vision.exists():
            pending = json.loads(args.pending_vision.read_text(encoding="utf-8"))
            print(f"Pending vision items (missing agent/map & no API key): {len(pending)}")
        return 0

    if args.command == "search":
        results = search_videos(
            db_path=args.db,
            agent=args.agent,
            map_name=args.map_name,
            patch=args.patch,
            player=args.player,
            query=args.query,
            limit=args.limit,
        )
        if args.json:
            print(json.dumps(results, ensure_ascii=False, indent=2))
            return 0
        print(f"Found {len(results)} matching VOD(s):")
        for r in results:
            ts_info = f" | t={r['start_sec']}s" if r.get("start_sec") is not None else ""
            print(
                f"- [{r['agent']} | {r['map']} | Patch {r['patch']} | {r['player']}{ts_info}] "
                f"{r['title']} ({r['published_at']}) -> {r['url']}"
            )
        return 0

    if args.command == "stats":
        stats = compute_stats(args.db)
        if args.json:
            print(json.dumps(stats, ensure_ascii=False, indent=2))
            return 0
        print(f"Total videos: {stats['total_videos']}")
        print("\nField Identification Rates:")
        for field, info in stats["field_rates"].items():
            conf = stats["confidence_breakdown"][field]
            print(
                f"  {field:7s}: {info['identified']}/{info['total']} ({info['rate_pct']}%) "
                f"[high={conf['high']}, medium={conf['medium']}, none={conf['none']}]"
            )
        print("\nStage Cumulative Rates:")
        for stage, fields_map in stats.get("stage_rates", {}).items():
            parts = [
                f"{f}={d['identified']}/{d['total']} ({d['rate_pct']}%, +{d['added']})"
                for f, d in fields_map.items()
            ]
            print(f"  {stage:8s}: " + " | ".join(parts))
        print(f"\nConflicts: {stats.get('conflicts_count', 0)}")
        print("\nAgent Counts:")
        for agent, cnt in stats["agent_counts"].items():
            print(f"  {agent:12s}: {cnt}")
        return 0

    if args.command == "serve":
        run_server(args.db, host=args.host, port=args.port)
        return 0

    if args.command == "identify-stage1":
        summary = apply_stage1_to_db(
            db_path=args.db,
            raw_cache_path=args.raw_cache,
            player_handles_path=args.player_handles,
            pending_vision_path=args.pending_vision,
            thumbs_dir=args.thumbs_dir,
            storyboards_dir=args.storyboards_dir,
        )
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0

    if args.command == "export-site":
        payload = export_confirmed_videos(
            db_path=args.db,
            out_json_path=args.out,
            corrections_path=args.corrections,
        )
        print(f"Exported {payload['total']} confirmed videos to {args.out}")
        return 0

    if args.command == "apply-corrections":
        res = apply_corrections_to_db(db_path=args.db, corrections_path=args.corrections)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    if args.command == "correct":
        updates: dict[str, str] = {}
        if args.map_name is not None:
            updates["map"] = args.map_name
        if args.agent is not None:
            updates["agent"] = args.agent
        if args.player is not None:
            updates["player"] = args.player
        if args.patch is not None:
            updates["patch"] = args.patch
        if not updates:
            parser.error("correct requires at least one of --map, --agent, --player, --patch")
        corr_path = resolve_corrections_path(args.db, args.corrections)
        up_res = upsert_correction_entry(corr_path, args.video_id, updates, note=args.note)
        db_res = apply_corrections_to_db(args.db, corrections_path=corr_path)
        out: dict[str, object] = {"correction": up_res, "db": db_res}
        if not args.no_export:
            payload = export_confirmed_videos(
                db_path=args.db,
                out_json_path=args.out,
                corrections_path=corr_path,
            )
            out["exported_total"] = payload["total"]
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0

    if args.command == "scrutinize-maps":
        state = run_map_scrutiny_batches(
            db_path=args.db,
            v26_dir=args.v26_dir,
            out_dir=args.out_dir,
            thumbs_dir=args.thumbs_dir,
            storyboards_dir=args.storyboards_dir,
            batch_size=args.batch_size,
            resume=not args.no_resume,
            fetch_missing_storyboards=args.fetch_storyboards,
        )
        print(json.dumps(state, ensure_ascii=False, indent=2))
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
