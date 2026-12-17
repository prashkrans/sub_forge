"""ffmpeg / ffprobe wrappers.

ffmpeg runs with cwd set to the job directory and refers to the subtitle file and fonts folder by plain relative
names, so user file names containing ':', ',', quotes, '#' or emoji never reach the filtergraph parser.
"""
from __future__ import annotations

import json
import logging
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

log = logging.getLogger(__name__)

# The `ass` filter lets us force HarfBuzz complex shaping (required for Devanagari matras and conjuncts);
# the `subtitles` filter in common ffmpeg builds falls back to simple shaping and garbles Indic scripts.
SUBS_FILTER = "ass=subs.ass:fontsdir=fonts:shaping=complex"


@dataclass
class VideoInfo:
    width: int
    height: int
    duration: float
    has_audio: bool


def probe(path: str | Path) -> VideoInfo:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(path)],
        capture_output=True, text=True, check=True,
    ).stdout
    data = json.loads(out)
    video = next((s for s in data["streams"] if s.get("codec_type") == "video"), None)
    if video is None:
        raise ValueError("No video stream found")
    w, h = int(video["width"]), int(video["height"])
    rotation = 0
    for sd in video.get("side_data_list", []):
        if "rotation" in sd:
            rotation = int(sd["rotation"])
    rotation = int(video.get("tags", {}).get("rotate", rotation))
    if abs(rotation) % 180 == 90:  # Phone videos store portrait as rotated landscape
        w, h = h, w
    duration = float(data["format"].get("duration") or video.get("duration") or 0)
    has_audio = any(s.get("codec_type") == "audio" for s in data["streams"])
    return VideoInfo(w, h, duration, has_audio)


def _run_with_progress(cmd: list[str], cwd: Path, duration: float, on_progress: Optional[Callable[[float], None]]):
    proc = subprocess.Popen(cmd + ["-progress", "pipe:1", "-nostats"], cwd=cwd, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True)
    for line in proc.stdout:
        if on_progress and line.startswith("out_time_us=") and duration > 0:
            try:
                on_progress(min(int(line.split("=", 1)[1]) / 1e6 / duration, 1.0))
            except ValueError:
                pass
    stderr = proc.stderr.read()
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg failed:\n{stderr[-2000:]}")


def burn(video: Path, job_dir: Path, out_path: Path, crf: int, preset: str, duration: float,
         on_progress: Optional[Callable[[float], None]] = None) -> Path:
    """Burn job_dir/subs.ass (with fonts from job_dir/fonts) into the video."""
    base = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(Path(video).resolve()), "-vf", SUBS_FILTER,
            "-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    target = [str(Path(out_path).resolve())]
    try:
        _run_with_progress(base + ["-c:a", "copy"] + target, job_dir, duration, on_progress)
    except RuntimeError as e:
        # Some source audio codecs (e.g. Vorbis) cannot be copied into MP4; re-encode instead
        log.warning("Audio stream copy failed, re-encoding to AAC: %s", str(e)[-300:])
        _run_with_progress(base + ["-c:a", "aac", "-b:a", "192k"] + target, job_dir, duration, on_progress)
    return out_path


def preview_frame(video: Path, job_dir: Path, at_seconds: float, out_path: Path, max_height: int = 720) -> Path:
    # -copyts keeps original timestamps after the fast input seek, so the subtitles line up with the frame
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{at_seconds:.3f}", "-copyts", "-i", str(Path(video).resolve()),
         "-vf", f"{SUBS_FILTER},scale=-2:'min({max_height},ih)'", "-frames:v", "1", str(Path(out_path).resolve())],
        cwd=job_dir, check=True, capture_output=True,
    )
    return out_path


def preview_clip(video: Path, job_dir: Path, at_seconds: float, out_path: Path, seconds: float = 4,
                 max_height: int = 720) -> Path:
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{at_seconds:.3f}", "-copyts", "-i", str(Path(video).resolve()),
         "-t", f"{seconds}", "-vf", f"{SUBS_FILTER},scale=-2:'min({max_height},ih)',setpts=PTS-STARTPTS",
         "-af", "asetpts=PTS-STARTPTS", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "26",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", str(Path(out_path).resolve())],
        cwd=job_dir, check=True, capture_output=True,
    )
    return out_path
