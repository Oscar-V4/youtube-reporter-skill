# YouTube Reporter

<p align="center">
  <a href="../README.md">한국어</a> |
  <b>English</b> |
  <a href="README.zh-CN.md">简体中文</a>
</p>

**YouTube Reporter turns YouTube links into source-grounded reports that agents can read, reuse, and verify.**  
It defaults to fast transcript-first extraction. When the user asks for screenshots, slides, code, charts, UI demos, or visual evidence, it escalates to sparse visual capture and links key frames back to timestamped sections.

- Preserves YouTube metadata, manual/automatic captions, and timestamped transcript cues.
- Splits transcript text into semantic-ish sections with evidence spans.
- Avoids full video downloads in light mode.
- Captures only high-signal frames in visual mode.
- Writes `capture_plan.json` so an agent can request additional screenshots later.
- Includes a Google Drive-ready `drive_assets` mapping for durable video knowledge vaults.

## Quick Install

Share this prompt with a coding agent such as Codex, Claude Code, or Antigravity:

```text
Please inspect this GitHub repo and install the YouTube Reporter agent skill:
https://github.com/Oscar-V4/youtube-reporter-skill

Detect the agent environment you are running in.
- If this is Codex, install it into ~/.codex/skills/youtube-reporter.
- If this is Claude Code, install it into ~/.claude/skills/youtube-reporter.
- If this is another agent, check whether it supports SKILL.md-based skill folders and install it in the closest user-level skill location.
- Use a built-in skill installer if available; otherwise clone the repo and copy skills/youtube-reporter into the user skill directory.

After installation, read skills/youtube-reporter/SKILL.md and README.md, then explain:
1. when I should use $youtube-reporter
2. the difference between light mode and visual mode
3. three starter prompts to test it
```

Direct Codex install:

```bash
python3 ~/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py \
  --repo Oscar-V4/youtube-reporter-skill \
  --path skills/youtube-reporter
```

Or clone this repo and run:

```bash
./install.sh --target codex
```

Restart your agent app after installation, then invoke the skill with `$youtube-reporter`.

## Runtime Requirements

| Capability | Requirements |
|---|---|
| Basic transcript-first extraction | Python 3.10+, internet access, `yt-dlp` Python package |
| Visual frame capture | Basic requirements + `ffmpeg` |
| Google Drive storage | Google Drive API/OAuth or a Drive connector |
| Videos without captions | OpenAI transcription API, Whisper, or another ASR tool |
| OCR/vision on screenshots | A vision-capable model such as OpenAI vision |

Local environment example:

```bash
cd skills/youtube-reporter
python3 -m venv .venv
.venv/bin/python -m pip install -r scripts/requirements.txt
```

For visual mode on macOS:

```bash
brew install ffmpeg
```

## When To Use It

| Situation | Say this |
|---|---|
| Understand a YouTube video quickly | `$youtube-reporter Summarize what I need to know from this video with timestamp evidence: <URL>` |
| Prepare for a class or meeting | `$youtube-reporter Extract every submission, preparation item, deadline, and checklist from this orientation video: <URL>` |
| Create an agent-readable report | `$youtube-reporter Turn this lecture into a source-grounded report with evidence spans.` |
| Screen content matters | `$youtube-reporter This video relies on slides and charts. Use visual mode and extract key frames: <URL>` |
| You want lightweight archival first | `$youtube-reporter Extract lightly now and leave a capture plan for sections that may need screenshots later.` |
| You want a Drive-backed vault | `$youtube-reporter Prepare a Drive-ready manifest for transcript, frames, and digest artifacts.` |

## Output Shape

The extractor writes one folder per video:

```text
<output-dir>/<video_id>-<title>/
├── manifest.json
├── metadata.json
├── transcript.json
├── transcript.vtt
├── sections_draft.json
├── capture_plan.json
├── digest_skeleton.md
├── frames/              # visual mode only
└── frame_index.json     # visual mode only
```

The agent usually turns this evidence pack into:

- **Goal Answer**: the direct answer to the user's request
- **Timestamped Checklist**: tasks, submissions, preparation items, and deadlines
- **Evidence Notes**: transcript timestamp support for each concrete item
- **Unknowns / Verify**: caption errors or policy details that need confirmation
- **Visual Evidence**: inspected frames and frame paths when visual mode was used
- **Next Capture Plan**: timestamps worth capturing later

## Compatibility

This repo is packaged as a `SKILL.md`-based agent skill. Codex and Claude Code can install it as a user skill. Other agents can still use it by reading `skills/youtube-reporter/SKILL.md`, though automatic skill discovery rules vary by product.

## Safety Boundaries

YouTube Reporter uses metadata and captions from public or user-accessible videos by default. It should not upload private or copyrighted material to shared storage without confirming the intended destination and sharing policy. Unofficial caption extraction can break when YouTube changes, so outputs should preserve transcript source and uncertainty.
