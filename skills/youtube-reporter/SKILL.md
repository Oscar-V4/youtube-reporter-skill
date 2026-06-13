---
name: youtube-reporter
description: Extract source-grounded, agent-ready knowledge from YouTube URLs. Use when a user gives a YouTube link and asks Codex to understand, summarize, archive, prepare from, study, analyze, or reuse the video's content; use the light transcript-first protocol by default, and use the enhanced visual protocol when the user asks for screenshots, visual evidence, slides, code shown on screen, charts, UI demos, or image-heavy extraction. Also use when building a Google Drive-backed video knowledge vault or on-demand frame capture workflow.
---

# YouTube Reporter

## Core Idea

Treat YouTube as a source to ingest, not a file to hoard. Default to a fast transcript-first digest with evidence spans. Escalate to visual extraction only when the user asks for screenshots/images or when the transcript clearly depends on screen content.

## Mode Decision

- **Light mode**: Use by default for "summarize this", "extract what I need", "prepare from this video", "make notes", or any task where transcript and metadata are enough.
- **Enhanced visual mode**: Use when the user asks for screenshots, visuals, slides, screen content, charts, code, demos, UI, or "capture important frames".
- **On-demand visual mode**: Use after light mode when a later question needs specific evidence from a timestamp range. Capture only the requested range or high-need sections.

## Quick Start

Run the bundled extractor from the skill root:

```bash
python3 scripts/youtube_intake.py "https://youtu.be/VIDEO_ID" \
  --goal "what the user needs from this video" \
  --output-dir ./youtube-vault
```

For visual extraction:

```bash
python3 scripts/youtube_intake.py "https://youtu.be/VIDEO_ID" \
  --goal "extract slide/code/chart evidence" \
  --mode visual \
  --max-frames 40 \
  --output-dir ./youtube-vault
```

If dependencies are missing, create a project-local environment; do not install globally unless the user explicitly asks:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r scripts/requirements.txt
.venv/bin/python scripts/youtube_intake.py "https://youtu.be/VIDEO_ID" --goal "..."
```

## Workflow

1. **Collect raw evidence**
   - Fetch video metadata with `yt-dlp`.
   - Prefer manual captions, then automatic captions.
   - Preserve timestamped transcript as `transcript.json` and `transcript.vtt`.
   - Do not download the whole video in light mode.

2. **Build agent-readable structure**
   - Create `sections_draft.json` with start/end, transcript text, visual need score, and evidence references.
   - Create `capture_plan.json` with candidate timestamps for possible screenshots.
   - Create `digest_skeleton.md` as a scaffold for Codex to complete with source-grounded notes.

3. **Write the final digest**
   - Read `metadata.json`, `transcript.json`, and `sections_draft.json`.
   - Produce the user's requested output in their language.
   - Keep practical answers tied to timestamps.
   - Separate confirmed transcript facts from inference.
   - Preserve uncertainty when captions are poor or missing.

4. **Escalate to visuals only when needed**
   - Use `--mode visual` or rerun on a timestamp range when the user needs screen evidence.
   - Capture sparse frames first; avoid dense screenshots unless the user explicitly asks.
   - For each frame, add a short visual caption/OCR note if a vision-capable model is available.

5. **Store large assets outside local cache**
   - Keep local SQLite/JSON indexes small.
   - Store frames, transcripts, and final digests in Google Drive when the user wants a durable vault.
   - Record Google Drive file IDs in `manifest.json` or `drive_assets.json`.

## Output Artifacts

The extractor writes one folder per video:

```text
<output-dir>/<video_id>/
  manifest.json
  metadata.json
  transcript.json
  transcript.vtt
  sections_draft.json
  capture_plan.json
  digest_skeleton.md
  frames/              # visual mode only
  frame_index.json     # visual mode only
```

Read `references/data-model.md` when changing schemas or writing downstream tools. Read `references/visual-and-drive.md` before implementing Google Drive upload, OCR, or dense frame capture.

## Quality Rules

- Preserve original evidence before summarizing.
- Use timestamps aggressively; a useful digest should let an agent jump back to the source.
- Avoid saving whole video files by default.
- Prefer sparse, high-signal frames over many low-value screenshots.
- Treat unofficial transcript extraction as brittle; keep fallback paths.
- Do not imply visual facts unless the visual protocol actually inspected frames.
- Do not upload to Google Drive or other services unless the user requested durable external storage or the current task requires it.
