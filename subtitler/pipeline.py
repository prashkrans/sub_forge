"""High-level operations used by the UI: jobs, subtitle building, previews and the final render."""
from __future__ import annotations

import logging
import re
import shutil
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

from . import ass, config, exports, fonts, media, scripts
from .models import Segments, apply_text_edits, flatten, segments_from_dicts, segments_to_dicts
from .style import VIDEO_QUALITIES, StyleOptions

log = logging.getLogger(__name__)
PREVIEW_WINDOW_MS = 12_000


def safe_stem(name: str) -> str:
    stem = re.sub(r"[^\w\-]+", "_", Path(name).stem, flags=re.ASCII).strip("_")
    return (stem or "video")[:60]


def new_job(video_path: str) -> dict:
    info = media.probe(video_path)
    job_id = f"{datetime.now():%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:6]}"
    job_dir = config.JOBS_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    return {
        "id": job_id, "dir": str(job_dir), "video": str(video_path), "stem": safe_stem(video_path),
        "width": info.width, "height": info.height, "duration": info.duration, "has_audio": info.has_audio,
        "segments": [], "language": "",
    }


def set_segments(job: dict, segments: Segments, language: str) -> dict:
    return {**job, "segments": segments_to_dicts(segments), "language": language}


def job_segments(job: dict, transcript_text: Optional[str]) -> Segments:
    segments = segments_from_dicts(job["segments"])
    if transcript_text is not None and transcript_text.strip():
        return apply_text_edits(segments, transcript_text)
    return segments


def needs_devanagari(job: dict, transcript_text: str, output_script: str) -> bool:
    if output_script == "Devanagari":
        return True
    if output_script == "Roman (Hinglish)":
        return False
    return bool(scripts.DEVANAGARI_RE.search(transcript_text or ""))


def build_lines(job: dict, transcript_text: str, style: StyleOptions,
                window: Optional[tuple[int, int]] = None,
                progress: Callable = lambda x, **k: x) -> list[ass.Line]:
    words = flatten(job_segments(job, transcript_text))
    if window:
        lo, hi = window
        words = [w for w in words if w.end >= lo and w.start <= hi]
    pending = scripts.words_needing_model(words, style.output_script)
    if pending:
        scripts.warm_up(pending, style.output_script,
                        progress=lambda it: progress(it, desc="Converting script", total=len(pending)))
    words = scripts.convert_words(words, style.output_script, style.uppercase)
    return ass.group_lines(words, style.max_words_per_line, style.max_chars_per_line)


def write_subtitles(job: dict, lines: list[ass.Line], style: StyleOptions, work_dir: Path) -> Path:
    font = fonts.get_font(style.font)
    canvas = ass.canvas_for(job["width"], job["height"])
    work_dir.mkdir(parents=True, exist_ok=True)
    ass_path = work_dir / "subs.ass"
    ass_path.write_text(ass.build_ass(lines, style, canvas, font.render_family, title=job["stem"]), encoding="utf-8")
    fonts.prepare_fonts_dir(font, work_dir / "fonts")
    return ass_path


def default_preview_time(job: dict) -> float:
    words = flatten(segments_from_dicts(job["segments"]))
    if not words:
        return min(1.0, job["duration"] / 2)
    first = words[: min(3, len(words))]
    return round((first[0].start + first[-1].end) / 2000, 2)


def _preview_setup(job: dict, transcript_text: str, style: StyleOptions, at: float) -> Path:
    at_ms = int(at * 1000)
    lines = build_lines(job, transcript_text, style, window=(at_ms - PREVIEW_WINDOW_MS, at_ms + PREVIEW_WINDOW_MS))
    work = Path(job["dir"]) / f"preview-{uuid.uuid4().hex[:6]}"
    write_subtitles(job, lines, style, work)
    return work


def render_preview_frame(job: dict, transcript_text: str, style: StyleOptions, at: float) -> str:
    work = _preview_setup(job, transcript_text, style, at)
    out = Path(job["dir"]) / f"frame-{uuid.uuid4().hex[:6]}.png"
    try:
        media.preview_frame(Path(job["video"]), work, at, out)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return str(out)


def render_preview_clip(job: dict, transcript_text: str, style: StyleOptions, at: float, seconds: float = 4) -> str:
    work = _preview_setup(job, transcript_text, style, at)
    out = Path(job["dir"]) / f"clip-{uuid.uuid4().hex[:6]}.mp4"
    try:
        media.preview_clip(Path(job["video"]), work, at, out, seconds=seconds)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return str(out)


def render_final(job: dict, transcript_text: str, style: StyleOptions,
                 progress: Callable = lambda x, **k: x,
                 on_progress: Optional[Callable[[float], None]] = None) -> dict[str, str]:
    lines = build_lines(job, transcript_text, style, progress=progress)
    if not lines:
        raise ValueError("The transcript is empty - nothing to render")
    out_dir = Path(job["dir"]) / "output"
    work = Path(job["dir"]) / "render"
    ass_path = write_subtitles(job, lines, style, work)
    out_dir.mkdir(exist_ok=True)
    stem = job["stem"]
    paths = {
        "video": out_dir / f"{stem}_subtitled.mp4",
        "srt": out_dir / f"{stem}.srt",
        "vtt": out_dir / f"{stem}.vtt",
        "ass": out_dir / f"{stem}.ass",
    }
    paths["srt"].write_text(exports.to_srt(lines), encoding="utf-8")
    paths["vtt"].write_text(exports.to_vtt(lines), encoding="utf-8")
    shutil.copy2(ass_path, paths["ass"])
    crf, preset = VIDEO_QUALITIES[style.video_quality]
    started = time.time()
    media.burn(Path(job["video"]), work, paths["video"], crf, preset, job["duration"], on_progress)
    log.info("Rendered %s in %.1fs", paths["video"], time.time() - started)
    return {k: str(v) for k, v in paths.items()}


def cleanup_old_jobs(max_age_hours: float = config.JOB_MAX_AGE_HOURS) -> int:
    if not config.JOBS_DIR.exists():
        return 0
    cutoff = time.time() - max_age_hours * 3600
    removed = 0
    for d in config.JOBS_DIR.iterdir():
        if d.is_dir() and d.stat().st_mtime < cutoff:
            shutil.rmtree(d, ignore_errors=True)
            removed += 1
    return removed
