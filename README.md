<p align="center">
  <img src="assets/youtube-reporter-logo.svg" alt="YouTube Reporter logo" width="172">
</p>

# YouTube Reporter

<p align="center">
  <b>한국어</b> |
  <a href="docs/README.en.md">English</a> |
  <a href="docs/README.zh-CN.md">简体中文</a>
</p>

**YouTube Reporter는 유튜브 링크를 에이전트가 바로 읽고 활용할 수 있는 근거 기반 리포트로 바꾸는 스킬입니다.**  
기본은 빠른 transcript-first 추출입니다. 사용자가 화면, 슬라이드, 코드, 차트, UI 데모까지 필요하다고 말하면 sparse visual capture로 중요한 프레임만 뽑아 영상의 시각 정보까지 연결합니다.

- YouTube metadata, 수동/자동 자막, timestamped transcript를 보존합니다.
- transcript를 의미 단위 section으로 나누고, 각 section에 timestamp와 evidence span을 남깁니다.
- 기본 모드에서는 영상 전체를 다운로드하지 않아 빠르고 가볍게 동작합니다.
- visual mode에서는 화면 단서가 강한 구간만 골라 JPEG frame을 캡처합니다.
- `capture_plan.json`으로 나중에 에이전트가 필요한 구간을 추가 캡처할 수 있게 합니다.
- Google Drive-backed video vault를 만들 수 있도록 `drive_assets` 매핑 구조를 준비해 둡니다.
- 수업 준비, 회의 준비, 강의 요약, 튜토리얼 분석, 제품 데모 리서치, 영상 기반 체크리스트 작성에 잘 맞습니다.

## 빠른 설치

아래 프롬프트를 그대로 복사해서 Codex, Claude Code, Antigravity 같은 에이전트에게 붙여넣으세요.

```text
이 GitHub repo를 확인해서 YouTube Reporter 에이전트 스킬을 설치해줘:
https://github.com/Oscar-V4/youtube-reporter-skill

현재 네가 실행 중인 에이전트 환경을 감지해서 설치해.
- Codex 계열이면 ~/.codex/skills/youtube-reporter 에 설치해.
- Claude Code 계열이면 ~/.claude/skills/youtube-reporter 에 설치해.
- 다른 에이전트면 SKILL.md 기반 스킬 폴더를 지원하는지 확인하고, 가장 가까운 사용자 스킬 위치에 설치해.
- 전용 설치기가 있으면 사용하고, 없으면 repo를 clone한 뒤 skills/youtube-reporter 폴더를 사용자 스킬 디렉터리에 복사해.

설치 후 skills/youtube-reporter/SKILL.md와 README.md를 읽고,
1. 언제 $youtube-reporter를 쓰면 좋은지
2. 기본 모드와 visual mode의 차이
3. 첫 테스트 프롬프트 3개
를 간단히 알려줘.
```

직접 설치할 때:

```bash
python3 ~/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py \
  --repo Oscar-V4/youtube-reporter-skill \
  --path skills/youtube-reporter
```

또는 repo를 clone한 뒤:

```bash
./install.sh --target codex
```

설치 후 에이전트 앱을 재시작하면 `$youtube-reporter`로 호출할 수 있습니다.

## 실행 의존성

스킬 지침만 읽는 것은 별도 의존성이 거의 없습니다. 번들 extractor script를 실행하려면 아래가 필요합니다.

| 기능 | 필요한 것 |
|---|---|
| 기본 transcript-first 추출 | Python 3.10+, 인터넷 연결, `yt-dlp` Python package |
| 화면 캡처 visual mode | 기본 의존성 + `ffmpeg` |
| Google Drive 저장 | Google Drive API/OAuth 또는 Drive connector |
| 자막 없는 영상 ASR fallback | OpenAI transcription API, Whisper, 또는 별도 ASR 도구 |
| 캡처 이미지 OCR/vision 분석 | OpenAI vision 같은 vision-capable model |

로컬 가상환경 예시:

```bash
cd skills/youtube-reporter
python3 -m venv .venv
.venv/bin/python -m pip install -r scripts/requirements.txt
```

Mac에서 visual mode를 쓰려면:

```bash
brew install ffmpeg
```

## 언제 쓰면 좋은가

| 상황 | 이렇게 말하면 됩니다 |
|---|---|
| 유튜브 내용을 빠르게 이해하고 싶을 때 | `$youtube-reporter 이 영상에서 내가 알아야 할 핵심을 timestamp 근거와 함께 정리해줘: <URL>` |
| 수업/회의 준비사항을 뽑고 싶을 때 | `$youtube-reporter 이 오리엔테이션 영상에서 제출물, 준비물, 마감, 체크리스트를 꼼꼼히 확보해줘: <URL>` |
| 영상 기반 리포트를 만들고 싶을 때 | `$youtube-reporter 이 강의 영상을 agent-readable report로 정리해줘. 원문 근거를 남겨줘.` |
| 화면 자료가 중요할 때 | `$youtube-reporter 이 영상은 슬라이드와 화면이 중요해. visual mode로 중요한 프레임까지 추출해줘: <URL>` |
| 나중에 다시 파고들 자료가 필요할 때 | `$youtube-reporter 가볍게 먼저 추출하고, 화면이 필요한 구간은 capture_plan으로 남겨줘.` |
| Drive-backed vault가 필요할 때 | `$youtube-reporter Google Drive에 저장할 수 있는 구조로 transcript, frames, digest manifest를 만들어줘.` |

## 결과물은 어떻게 나오나

Extractor는 영상마다 하나의 폴더를 만들고 아래 artifact를 저장합니다.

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

에이전트는 이 evidence pack을 읽고 보통 아래처럼 최종 답변을 만듭니다.

- **Goal Answer**: 사용자가 요청한 목표에 바로 답하는 요약
- **Timestamped Checklist**: 제출물, 준비물, 할 일, 기한
- **Evidence Notes**: 각 항목의 transcript timestamp 근거
- **Unknowns / Verify**: 자막 오류, 공지 확인 필요, 화면 확인 필요 항목
- **Visual Evidence**: visual mode에서 실제 캡처한 프레임 요약과 경로
- **Next Capture Plan**: 추가로 캡처하면 좋은 timestamp 후보

## 기본 모드와 Visual Mode

**Light mode**는 기본값입니다.

- metadata와 transcript를 확보합니다.
- section draft와 capture plan을 만듭니다.
- 영상 전체를 다운로드하지 않습니다.
- 빠르게 수업 준비, 회의 준비, 강의 요약, 체크리스트를 만들 때 적합합니다.

**Visual mode**는 사용자가 화면까지 요청할 때 씁니다.

- transcript에서 "화면", "슬라이드", "표", "그래프", "코드", "보시면" 같은 시각 단서를 찾습니다.
- 중요한 timestamp만 골라 sparse frame을 캡처합니다.
- `frame_index.json`에 timestamp, section id, 캡처 이유, 로컬 경로, Drive file id 슬롯을 남깁니다.
- 모든 프레임을 저장하지 않기 때문에 로컬 용량을 크게 아낍니다.

## 에이전트 호환성

이 repo는 `SKILL.md` 기반 에이전트 스킬 구조로 패키징되어 있습니다. Codex와 Claude Code처럼 사용자 스킬 폴더를 읽는 에이전트에서는 그대로 설치할 수 있고, 다른 에이전트에서도 `skills/youtube-reporter/SKILL.md`를 읽게 하면 같은 지침으로 활용할 수 있습니다.

에이전트마다 스킬 자동 로딩 규칙은 다를 수 있으므로, 가장 확실한 방식은 위의 “빠른 설치” 프롬프트를 에이전트에게 붙여넣고 현재 환경에 맞게 설치하게 하는 것입니다.

## 안전 경계

YouTube Reporter는 기본적으로 공개 영상과 사용자가 접근 가능한 영상의 metadata/caption을 활용합니다.

- light mode에서는 영상 원본 전체를 저장하지 않습니다.
- visual mode에서도 sparse frame만 저장합니다.
- Google Drive 업로드는 사용자가 요청하거나 저장 위치/공유 정책이 분명할 때만 수행해야 합니다.
- unofficial caption extraction은 YouTube 변경에 영향을 받을 수 있으므로 transcript source와 불확실성을 남겨야 합니다.
- 저작권이 있는 영상, 비공개 수업 자료, 민감한 회의 영상은 저장/공유 범위를 확인한 뒤 처리해야 합니다.

## 스킬 전문

<details>
<summary><code>skills/youtube-reporter/SKILL.md</code> 전문 보기</summary>

````markdown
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
````

</details>

## 저장소 구조

```text
youtube-reporter-skill/
├── README.md
├── assets/
│   └── youtube-reporter-logo.svg
├── docs/
│   ├── README.en.md
│   └── README.zh-CN.md
├── install.sh
└── skills/
    └── youtube-reporter/
        ├── SKILL.md
        ├── agents/
        │   └── openai.yaml
        ├── references/
        │   ├── data-model.md
        │   └── visual-and-drive.md
        └── scripts/
            ├── requirements.txt
            └── youtube_intake.py
```
