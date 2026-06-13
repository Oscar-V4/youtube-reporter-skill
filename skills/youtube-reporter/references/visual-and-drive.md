# Visual And Drive Protocol

Use this reference when the user asks for screenshots, image-heavy extraction, or durable Google Drive storage.

## Visual Extraction Levels

1. **Sparse visual**
   - Capture at chapter starts, high `visual_need_score` sections, and explicit transcript cues.
   - Good default: 20-80 frames total.

2. **Focused range**
   - Capture every 2-5 seconds inside a specific timestamp range.
   - Use when the user asks about one demo, chart, slide sequence, or confusing moment.

3. **Dense visual**
   - Scene-change detection or frequent captures across the whole video.
   - Use only when the user explicitly asks; storage and vision cost grow fast.

## Visual Need Signals

Raise priority when transcript contains terms like:

- "look", "shown", "screen", "slide", "chart", "graph", "table"
- "code", "terminal", "demo", "UI", "button", "menu"
- Korean equivalents: "화면", "슬라이드", "자료", "표", "그래프", "코드", "보시면", "여기", "사진", "이미지"

Also raise priority for chapter boundaries and long transcript gaps.

## Frame Storage Defaults

- Format: JPEG by default for ffmpeg compatibility; WebP is acceptable when the local encoder supports it.
- Width: 1280px max unless the user needs fine text/code.
- Naming: `<seconds>_<section_id>_<reason>.jpg` or `.webp`.
- Keep `frame_index.json` with timestamp, section id, reason, local path, optional Drive file id, and optional OCR/vision notes.

## Google Drive Storage

Use Drive as asset storage, not the primary database.

Local:

- `manifest.json`
- `metadata.json`
- `transcript.json`
- `sections_draft.json`
- small search index

Drive:

- key frames
- transcript exports
- final digest markdown/pdf
- optional audio snippets

Suggested Drive layout:

```text
YouTube Digests/
  <channel>/
    <video_id> - <short_title>/
      metadata.json
      transcript.vtt
      transcript.json
      digest.md
      sections_draft.json
      capture_plan.json
      frames/
```

When using a Google Drive connector, upload artifacts after extraction and patch `manifest.json`:

```json
{
  "drive_assets": {
    "folder_id": "...",
    "digest_md": "...",
    "frames": {
      "frame_0001": "..."
    }
  }
}
```

Do not upload private, copyrighted, or sensitive materials to shared folders without confirming the user's intended storage location and sharing policy.
