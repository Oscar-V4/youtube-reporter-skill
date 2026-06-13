# Data Model

Use this reference when extending the extractor, creating a storage layer, or writing downstream agents.

## Manifest

`manifest.json` is the top-level index for a video ingest.

```json
{
  "schema": "youtube-reporter/v1",
  "video_id": "abc123",
  "source_url": "https://youtu.be/abc123",
  "mode": "light",
  "goal": "user goal",
  "created_at": "2026-06-13T00:00:00Z",
  "artifacts": {
    "metadata": "metadata.json",
    "transcript": "transcript.json",
    "sections": "sections_draft.json",
    "capture_plan": "capture_plan.json"
  },
  "drive_assets": {}
}
```

## Transcript Cue

```json
{
  "id": "cue_00042",
  "start": 123.45,
  "end": 129.8,
  "duration": 6.35,
  "text": "caption text",
  "source": "manual_caption|auto_caption|asr",
  "language": "ko"
}
```

## Section Draft

Sections are working chunks, not final claims. Codex should use them as evidence spans while writing the final digest.

```json
{
  "id": "sec_0004",
  "start": 420.0,
  "end": 510.5,
  "title_hint": "first meaningful phrase or chapter title",
  "text": "merged transcript chunk",
  "cue_ids": ["cue_00080", "cue_00081"],
  "visual_need_score": 0.6,
  "visual_need_reasons": ["slide cue", "screen reference"],
  "keywords": ["assignment", "deadline"]
}
```

## Capture Plan

```json
{
  "strategy": "sparse",
  "candidates": [
    {
      "timestamp": 642.3,
      "section_id": "sec_0008",
      "reason": "high visual need: chart/code/screen cue",
      "priority": 0.9
    }
  ]
}
```

## Final Digest Expectations

The final digest should normally include:

- User-goal answer first.
- Timestamped checklist or timeline.
- Important unknowns or places to verify.
- Source evidence references with timestamps.
- Visual evidence section only if frames were actually inspected.

For school, meeting, or preparation tasks, prefer:

- Required submissions.
- Preparation materials.
- Due dates or timing.
- Evaluation criteria.
- Roles or responsibilities.
- Questions to ask the teacher/host.
- Source timestamps for each item.
