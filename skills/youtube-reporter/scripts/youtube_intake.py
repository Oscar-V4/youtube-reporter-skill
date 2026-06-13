#!/usr/bin/env python3
"""Extract agent-ready YouTube metadata, transcripts, section drafts, and frames.

This script intentionally avoids LLM calls. It gathers durable evidence and
creates scaffold artifacts that Codex can turn into a source-grounded digest.
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import urllib.request
from pathlib import Path
from typing import Any


VISUAL_PATTERNS = [
    r"\blook\b",
    r"\bshown?\b",
    r"\bscreen\b",
    r"\bslide\b",
    r"\bchart\b",
    r"\bgraph\b",
    r"\btable\b",
    r"\bcode\b",
    r"\bterminal\b",
    r"\bdemo\b",
    r"\bui\b",
    r"\bbutton\b",
    r"\bmenu\b",
    r"화면",
    r"슬라이드",
    r"자료",
    r"표",
    r"그래프",
    r"코드",
    r"보시면",
    r"여기",
    r"사진",
    r"이미지",
]

PREP_KEYWORDS = [
    "submit",
    "submission",
    "prepare",
    "assignment",
    "homework",
    "deadline",
    "due",
    "requirement",
    "bring",
    "write",
    "read",
    "checklist",
    "제출",
    "준비",
    "과제",
    "숙제",
    "기한",
    "마감",
    "작성",
    "읽",
    "가져",
    "필수",
    "해야",
    "수업",
    "탐구",
]


def fail(message: str) -> None:
    print(f"error: {message}", file=sys.stderr)
    sys.exit(1)


def utc_now() -> str:
    return dt.datetime.now(dt.UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def safe_name(value: str, limit: int = 72) -> str:
    value = re.sub(r"[^\w\s.-]+", "", value, flags=re.UNICODE).strip()
    value = re.sub(r"\s+", "-", value)
    return (value[:limit].strip("-._") or "youtube-video")


def load_yt_dlp() -> Any:
    try:
        import yt_dlp  # type: ignore
    except Exception as exc:  # pragma: no cover - depends on environment
        fail(
            "yt-dlp is not available. Install in a project-local venv with "
            "`python3 -m venv .venv && .venv/bin/python -m pip install -r scripts/requirements.txt`."
        )
    return yt_dlp


def extract_info(url: str, preferred_language: str) -> dict[str, Any]:
    yt_dlp = load_yt_dlp()
    opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "writesubtitles": True,
        "writeautomaticsub": True,
        "subtitleslangs": [preferred_language, "ko", "en", "all"],
        "extractor_args": {"youtube": {"skip": ["dash", "hls"]}},
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)
    if not isinstance(info, dict):
        fail("yt-dlp did not return video metadata.")
    return info


def choose_caption_track(info: dict[str, Any], preferred_language: str) -> tuple[str, str, dict[str, Any]] | None:
    lang_order = unique([preferred_language, "ko", "ko-orig", "en", "en-orig"])
    for group_name, source in [("manual_caption", info.get("subtitles") or {}), ("auto_caption", info.get("automatic_captions") or {})]:
        if not isinstance(source, dict):
            continue
        languages = list(source.keys())
        ordered_languages = []
        for lang in lang_order:
            ordered_languages.extend([candidate for candidate in languages if candidate == lang or candidate.startswith(lang + "-")])
        ordered_languages.extend([lang for lang in languages if lang not in ordered_languages])
        for lang in ordered_languages:
            entries = source.get(lang) or []
            if not isinstance(entries, list):
                continue
            for wanted_ext in ["json3", "vtt", "srv3", "ttml"]:
                for entry in entries:
                    if isinstance(entry, dict) and entry.get("url") and entry.get("ext") == wanted_ext:
                        return group_name, lang, entry
    return None


def unique(items: list[str]) -> list[str]:
    seen = set()
    out = []
    for item in items:
        if item and item not in seen:
            seen.add(item)
            out.append(item)
    return out


def fetch_text(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=45) as response:
        raw = response.read()
    return raw.decode("utf-8", errors="replace")


def clean_caption_text(text: str) -> str:
    text = html.unescape(text)
    text = re.sub(r"<[^>]+>", "", text)
    text = text.replace("\u200b", "")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def parse_json3(payload: str, source: str, language: str) -> list[dict[str, Any]]:
    data = json.loads(payload)
    cues = []
    events = data.get("events") or []
    for idx, event in enumerate(events):
        if "tStartMs" not in event or not event.get("segs"):
            continue
        text = clean_caption_text("".join(seg.get("utf8", "") for seg in event.get("segs", [])))
        if not text:
            continue
        start = float(event.get("tStartMs", 0)) / 1000.0
        duration = float(event.get("dDurationMs", 0) or 0) / 1000.0
        if duration <= 0 and idx + 1 < len(events) and "tStartMs" in events[idx + 1]:
            duration = max(0.1, (float(events[idx + 1]["tStartMs"]) / 1000.0) - start)
        end = start + max(duration, 0.1)
        cues.append(make_cue(len(cues), start, end, text, source, language))
    return merge_duplicate_cues(cues)


TIMESTAMP_RE = re.compile(
    r"(?P<start>(?:\d{2}:)?\d{2}:\d{2}[.,]\d{3})\s+-->\s+(?P<end>(?:\d{2}:)?\d{2}:\d{2}[.,]\d{3})"
)


def parse_vtt(payload: str, source: str, language: str) -> list[dict[str, Any]]:
    cues = []
    lines = payload.splitlines()
    idx = 0
    while idx < len(lines):
        match = TIMESTAMP_RE.search(lines[idx])
        if not match:
            idx += 1
            continue
        start = parse_timestamp(match.group("start"))
        end = parse_timestamp(match.group("end"))
        idx += 1
        text_lines = []
        while idx < len(lines) and lines[idx].strip():
            if "-->" not in lines[idx]:
                text_lines.append(lines[idx])
            idx += 1
        text = clean_caption_text(" ".join(text_lines))
        if text:
            cues.append(make_cue(len(cues), start, end, text, source, language))
    return merge_duplicate_cues(cues)


def parse_timestamp(value: str) -> float:
    value = value.replace(",", ".")
    parts = value.split(":")
    seconds = float(parts[-1])
    minutes = int(parts[-2])
    hours = int(parts[-3]) if len(parts) == 3 else 0
    return hours * 3600 + minutes * 60 + seconds


def make_cue(idx: int, start: float, end: float, text: str, source: str, language: str) -> dict[str, Any]:
    return {
        "id": f"cue_{idx:05d}",
        "start": round(start, 3),
        "end": round(max(end, start + 0.1), 3),
        "duration": round(max(end - start, 0.1), 3),
        "text": text,
        "source": source,
        "language": language,
    }


def merge_duplicate_cues(cues: list[dict[str, Any]]) -> list[dict[str, Any]]:
    merged = []
    previous_text = ""
    for cue in cues:
        text = cue["text"]
        if text == previous_text:
            continue
        if previous_text and text.startswith(previous_text) and len(text) - len(previous_text) < 24:
            if merged:
                merged[-1]["end"] = cue["end"]
                merged[-1]["duration"] = round(merged[-1]["end"] - merged[-1]["start"], 3)
            previous_text = text
            continue
        cue = dict(cue)
        cue["id"] = f"cue_{len(merged):05d}"
        merged.append(cue)
        previous_text = text
    return merged


def cues_to_vtt(cues: list[dict[str, Any]]) -> str:
    parts = ["WEBVTT", ""]
    for cue in cues:
        parts.extend(
            [
                cue["id"],
                f"{format_ts(cue['start'])} --> {format_ts(cue['end'])}",
                cue["text"],
                "",
            ]
        )
    return "\n".join(parts)


def format_ts(seconds: float) -> str:
    ms = int(round((seconds - int(seconds)) * 1000))
    total = int(seconds)
    s = total % 60
    m = (total // 60) % 60
    h = total // 3600
    return f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}"


def build_sections(cues: list[dict[str, Any]], target_seconds: int = 120, max_chars: int = 3500) -> list[dict[str, Any]]:
    sections = []
    current: list[dict[str, Any]] = []

    def flush() -> None:
        if not current:
            return
        text = " ".join(cue["text"] for cue in current)
        start = current[0]["start"]
        end = current[-1]["end"]
        score, reasons = visual_score(text)
        keywords = extract_keywords(text)
        section = {
            "id": f"sec_{len(sections):04d}",
            "start": round(start, 3),
            "end": round(end, 3),
            "duration": round(end - start, 3),
            "title_hint": make_title_hint(text),
            "text": text,
            "cue_ids": [cue["id"] for cue in current],
            "visual_need_score": score,
            "visual_need_reasons": reasons,
            "keywords": keywords,
        }
        sections.append(section)
        current.clear()

    for cue in cues:
        if not current:
            current.append(cue)
            continue
        span = cue["end"] - current[0]["start"]
        char_count = sum(len(item["text"]) for item in current) + len(cue["text"])
        gap = cue["start"] - current[-1]["end"]
        boundary = span >= target_seconds or char_count >= max_chars or gap > 8
        if boundary:
            flush()
        current.append(cue)
    flush()
    return sections


def visual_score(text: str) -> tuple[float, list[str]]:
    reasons = []
    lower = text.lower()
    for pattern in VISUAL_PATTERNS:
        if re.search(pattern, lower, flags=re.IGNORECASE):
            reasons.append(pattern.strip("\\b"))
    unique_reasons = unique(reasons)
    score = min(1.0, 0.15 + 0.18 * len(unique_reasons)) if unique_reasons else 0.0
    return round(score, 2), unique_reasons[:8]


def extract_keywords(text: str) -> list[str]:
    hits = []
    lower = text.lower()
    for word in PREP_KEYWORDS:
        if word.lower() in lower:
            hits.append(word)
    return unique(hits)[:12]


def make_title_hint(text: str) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return "Untitled section"
    sentence = re.split(r"(?<=[.!?。！？])\s+", text)[0]
    return sentence[:120]


def build_capture_plan(sections: list[dict[str, Any]], max_frames: int, mode: str) -> dict[str, Any]:
    candidates = []
    for section in sections:
        score = float(section.get("visual_need_score") or 0)
        has_keywords = bool(section.get("keywords"))
        if mode == "visual":
            priority = max(score, 0.35 if has_keywords else 0.2)
        else:
            priority = score
        if priority <= 0:
            continue
        timestamp = section["start"] + min(6.0, max(0.0, section["duration"] / 3))
        candidates.append(
            {
                "timestamp": round(timestamp, 3),
                "section_id": section["id"],
                "reason": ", ".join(section.get("visual_need_reasons") or section.get("keywords") or ["section sample"]),
                "priority": round(priority, 2),
            }
        )
    candidates.sort(key=lambda item: (-item["priority"], item["timestamp"]))
    if mode == "visual" and not candidates:
        for section in sections:
            candidates.append(
                {
                    "timestamp": round(section["start"] + min(5, section["duration"] / 2), 3),
                    "section_id": section["id"],
                    "reason": "fallback sparse section sample",
                    "priority": 0.2,
                }
            )
    return {"strategy": "sparse" if mode == "visual" else "plan-only", "candidates": candidates[:max_frames]}


def capture_frames(url: str, out_dir: Path, candidates: list[dict[str, Any]], width: int) -> list[dict[str, Any]]:
    if not candidates:
        return []
    if not shutil.which("ffmpeg"):
        print("warning: ffmpeg not found; skipping frame capture", file=sys.stderr)
        return []

    yt_dlp = load_yt_dlp()
    opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "format": "bestvideo[ext=mp4][height<=720]/best[ext=mp4][height<=720]/bestvideo[height<=720]/best",
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)
    stream_url = info.get("url") if isinstance(info, dict) else None
    if not stream_url:
        print("warning: could not resolve a direct video stream URL; skipping frame capture", file=sys.stderr)
        return []

    frames_dir = out_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    frame_index = []
    with tempfile.TemporaryDirectory() as tmp:
        for idx, candidate in enumerate(candidates):
            timestamp = float(candidate["timestamp"])
            filename = f"frame_{idx:04d}_{int(timestamp):06d}_{candidate['section_id']}.jpg"
            local_path = frames_dir / filename
            vf = f"scale='min({width},iw)':-2"
            cmd = [
                "ffmpeg",
                "-hide_banner",
                "-loglevel",
                "error",
                "-ss",
                str(timestamp),
                "-i",
                stream_url,
                "-frames:v",
                "1",
                "-vf",
                vf,
                "-q:v",
                "3",
                "-y",
                str(local_path),
            ]
            try:
                subprocess.run(cmd, check=True, timeout=60)
            except Exception as exc:  # pragma: no cover - environment dependent
                print(f"warning: frame capture failed at {timestamp}s: {exc}", file=sys.stderr)
                continue
            frame_index.append(
                {
                    "id": f"frame_{idx:04d}",
                    "timestamp": round(timestamp, 3),
                    "section_id": candidate["section_id"],
                    "reason": candidate["reason"],
                    "priority": candidate["priority"],
                    "path": str(local_path),
                    "ocr": None,
                    "visual_summary": None,
                    "drive_file_id": None,
                }
            )
    return frame_index


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def make_digest_skeleton(info: dict[str, Any], goal: str, sections: list[dict[str, Any]], mode: str) -> str:
    title = info.get("title") or "YouTube video"
    video_id = info.get("id") or "unknown"
    duration = info.get("duration")
    lines = [
        f"# {title}",
        "",
        f"- Video ID: `{video_id}`",
        f"- Mode: `{mode}`",
        f"- Duration: `{duration}` seconds" if duration else "- Duration: unknown",
        f"- Goal: {goal}" if goal else "- Goal: not specified",
        "",
        "## Agent Instructions",
        "",
        "Use `metadata.json`, `transcript.json`, and `sections_draft.json` to write the final source-grounded digest. Keep timestamps attached to concrete claims.",
        "",
        "## Section Drafts",
        "",
    ]
    for section in sections[:40]:
        lines.extend(
            [
                f"### {section['id']} [{format_compact(section['start'])}-{format_compact(section['end'])}]",
                "",
                f"Title hint: {section['title_hint']}",
                f"Visual need: {section['visual_need_score']} ({', '.join(section['visual_need_reasons']) or 'none'})",
                f"Keywords: {', '.join(section['keywords']) or 'none'}",
                "",
                textwrap.shorten(section["text"], width=900, placeholder=" ..."),
                "",
            ]
        )
    return "\n".join(lines).strip() + "\n"


def format_compact(seconds: float) -> str:
    total = int(seconds)
    s = total % 60
    m = (total // 60) % 60
    h = total // 3600
    if h:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s:02d}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--goal", default="")
    parser.add_argument("--mode", choices=["light", "visual"], default="light")
    parser.add_argument("--output-dir", default="youtube-vault")
    parser.add_argument("--language", default="ko")
    parser.add_argument("--max-frames", type=int, default=50)
    parser.add_argument("--frame-width", type=int, default=1280)
    args = parser.parse_args()

    info = extract_info(args.url, args.language)
    video_id = info.get("id") or safe_name(info.get("title") or "youtube-video")
    title = info.get("title") or video_id
    out_dir = Path(args.output_dir) / f"{video_id}-{safe_name(title, 48)}"
    out_dir.mkdir(parents=True, exist_ok=True)

    metadata = {
        "id": info.get("id"),
        "webpage_url": info.get("webpage_url") or args.url,
        "original_url": args.url,
        "title": title,
        "description": info.get("description"),
        "channel": info.get("channel") or info.get("uploader"),
        "channel_id": info.get("channel_id"),
        "upload_date": info.get("upload_date"),
        "duration": info.get("duration"),
        "view_count": info.get("view_count"),
        "like_count": info.get("like_count"),
        "comment_count": info.get("comment_count"),
        "tags": info.get("tags") or [],
        "categories": info.get("categories") or [],
        "chapters": info.get("chapters") or [],
        "thumbnail": info.get("thumbnail"),
        "extractor": info.get("extractor"),
    }

    track = choose_caption_track(info, args.language)
    if not track:
        fail("No usable manual or automatic captions found. Rerun with an ASR fallback workflow.")
    source, language, entry = track
    caption_payload = fetch_text(entry["url"])
    ext = entry.get("ext")
    if ext == "json3":
        cues = parse_json3(caption_payload, source, language)
    else:
        cues = parse_vtt(caption_payload, source, language)
    if not cues:
        fail("Caption track was found but no transcript cues could be parsed.")

    sections = build_sections(cues)
    capture_plan = build_capture_plan(sections, args.max_frames, args.mode)
    frame_index = []
    if args.mode == "visual":
        frame_index = capture_frames(args.url, out_dir, capture_plan["candidates"], args.frame_width)

    transcript = {
        "source": source,
        "language": language,
        "caption_ext": ext,
        "cue_count": len(cues),
        "cues": cues,
    }
    manifest = {
        "schema": "youtube-reporter/v1",
        "video_id": video_id,
        "source_url": metadata["webpage_url"],
        "mode": args.mode,
        "goal": args.goal,
        "created_at": utc_now(),
        "artifacts": {
            "metadata": "metadata.json",
            "transcript": "transcript.json",
            "transcript_vtt": "transcript.vtt",
            "sections": "sections_draft.json",
            "capture_plan": "capture_plan.json",
            "digest_skeleton": "digest_skeleton.md",
        },
        "drive_assets": {},
    }
    if frame_index:
        manifest["artifacts"]["frame_index"] = "frame_index.json"

    write_json(out_dir / "manifest.json", manifest)
    write_json(out_dir / "metadata.json", metadata)
    write_json(out_dir / "transcript.json", transcript)
    write_json(out_dir / "sections_draft.json", {"sections": sections})
    write_json(out_dir / "capture_plan.json", capture_plan)
    (out_dir / "transcript.vtt").write_text(cues_to_vtt(cues), encoding="utf-8")
    (out_dir / "digest_skeleton.md").write_text(make_digest_skeleton(metadata, args.goal, sections, args.mode), encoding="utf-8")
    if frame_index:
        write_json(out_dir / "frame_index.json", {"frames": frame_index})

    print(str(out_dir))


if __name__ == "__main__":
    main()
