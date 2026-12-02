# Valorant Ranked VOD Search DB (Prototype v1)

A searchable local database and Web/CLI interface for high-elo (**Immortal+ / Radiant / Pro**) Valorant ranked VODs and clips, linking directly to original YouTube videos without re-uploading or downloading video files.

## Design Decisions (v1)
- **Method A**: Searchable SQLite DB (`vod.db`) + direct links to original YouTube videos.
- **Target**: Immortal+ / Radiant / Pro ranked gameplay (any language/region).
- **Rank Verification**: Treated as a channel-level attribute in `sources.yaml` for v1 rather than per-video assertion.
- **Patch Inference Caveat**: Patch version is inferred from `published_at` against `patch_table.yaml`. Because a video's upload date may lag behind the actual match play date, patch inference confidence is always set to **`medium`**.
- **Image Recognition**:
  - Thumbnails are downloaded locally to `thumbnails/` solely for identification.
  - Local OCR (`rapidocr-onnxruntime`) extracts text from thumbnails (e.g., agent/map names rendered on thumbnails).
  - Gemini Vision (`GEMINI_API_KEY` / `GOOGLE_API_KEY` env var) is supported as a fallback when configured; if no key is present, unresolved videos are written to `pending_vision.json` with `unknown` and reason in `source_evidence`.

## Quick Start

```bash
pip install -e . --no-build-isolation --no-deps

# Collect 10 recent videos per channel (80 total), identify fields, and store in vod.db
vod-db collect --per-channel 10

# Check identification rates and agent counts
vod-db stats

# Search via CLI
vod-db search --agent Jett --map Ascent
vod-db search --patch 13.10 --player Meiy

# Start local Web UI (http://127.0.0.1:8765)
vod-db serve
```
