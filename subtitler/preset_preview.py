"""Short looping demo clips of a style on sample text, so presets can be compared without uploading a video."""
from __future__ import annotations

import hashlib
import json
import logging
import shutil
import subprocess
import threading
import uuid
from pathlib import Path

from . import ass, config, fonts, media, pipeline, scripts
from .models import Word
from .style import StyleOptions

log = logging.getLogger(__name__)

CACHE_VERSION = 1  # bump when the sample/background/rendering changes
WIDTH, HEIGHT = 960, 540
SECONDS = 4.8
MAX_CACHED = 300
HINDI_PRESETS = {"Hindi Bold", "Desi Spotlight", "Hindi Karaoke", "Hindi News", "Hindi Reels"}

_SAMPLES = {
    "en": [("Turn", 300, 560), ("your", 560, 760), ("videos", 760, 1160), ("into", 1160, 1360),
           ("scroll", 1360, 1760), ("stoppers", 1760, 2350), ("with", 2650, 2850), ("animated", 2850, 3350),
           ("subtitles!", 3350, 4100)],
    "hi": [("अपने", 300, 650), ("वीडियो", 650, 1100), ("को", 1100, 1300), ("बनाइए", 1300, 1850),
           ("और", 2100, 2300), ("भी", 2300, 2500), ("शानदार", 2500, 3150), ("सबटाइटल्स", 3150, 3800),
           ("के", 3800, 3950), ("साथ", 3950, 4300)],
}
_lock = threading.Lock()


def sample_words(lang: str) -> list[Word]:
    return [Word(s, e, t) for t, s, e in _SAMPLES[lang]]


def _background() -> Path:
    """An animated gradient, generated once."""
    path = config.PRESET_PREVIEWS_DIR / f"background-v{CACHE_VERSION}.mp4"
    if path.exists():
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp.mp4")
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi",
         "-i", f"gradients=s={WIDTH}x{HEIGHT}:c0=0x0f172a:c1=0x312e81:c2=0x134e4a:c3=0x4a1d3f:nb_colors=4"
               f":speed=0.012:d={SECONDS + 0.5}:r=30",
         "-f", "lavfi", "-i", f"anullsrc=r=44100:cl=mono:d={SECONDS + 0.5}", "-shortest",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-pix_fmt", "yuv420p", "-c:a", "aac", str(tmp)],
        check=True, capture_output=True,
    )
    tmp.replace(path)
    return path


def language_for(preset_name: str, job: dict | None, transcript: str, output_script: str) -> str:
    """Hindi sample if the user's subtitles will be Devanagari, or (before transcribing) for Hindi presets."""
    if output_script == "Devanagari":
        return "hi"
    if output_script == "Roman (Hinglish)":
        return "en"
    if transcript and transcript.strip():
        return "hi" if scripts.DEVANAGARI_RE.search(transcript) else "en"
    return "hi" if preset_name in HINDI_PRESETS else "en"


def _fit_font(style: StyleOptions, lang: str) -> StyleOptions:
    labels = [f.label for f in fonts.fonts_for(needs_devanagari=lang == "hi", needs_latin=lang == "en")]
    if style.font not in labels:
        style = StyleOptions.from_dict({**style.to_dict(), "font": "Mukta" if "Mukta" in labels else labels[0]})
    return style


def _key(style: StyleOptions, lang: str) -> str:
    blob = json.dumps({"v": CACHE_VERSION, "lang": lang, "style": style.to_dict()}, sort_keys=True)
    return hashlib.sha1(blob.encode()).hexdigest()[:16]


def render(style: StyleOptions, lang: str = "en") -> Path:
    """Render (or fetch from cache) a looping demo clip of `style` on the sample text."""
    style = _fit_font(StyleOptions.from_dict({**style.to_dict(), "output_script": "As transcribed"}), lang)
    out = config.PRESET_PREVIEWS_DIR / f"preset-{_key(style, lang)}.mp4"
    if out.exists():
        return out
    background = _background()
    words = scripts.convert_words(sample_words(lang), "As transcribed", style.uppercase)
    lines = ass.group_lines(words, style.max_words_per_line, style.max_chars_per_line)
    job = {"width": WIDTH, "height": HEIGHT, "stem": "preset-preview"}
    work = config.PRESET_PREVIEWS_DIR / f"work-{uuid.uuid4().hex[:8]}"
    tmp = out.with_name(f"{out.stem}-{uuid.uuid4().hex[:6]}.tmp.mp4")
    try:
        pipeline.write_subtitles(job, lines, style, work)
        media.preview_clip(background, work, 0, tmp, seconds=SECONDS)
        tmp.replace(out)
    finally:
        shutil.rmtree(work, ignore_errors=True)
        tmp.unlink(missing_ok=True)
    return out


def prune(max_files: int = MAX_CACHED) -> None:
    clips = sorted(config.PRESET_PREVIEWS_DIR.glob("preset-*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True)
    for old in clips[max_files:]:
        old.unlink(missing_ok=True)


def warm_up(names_and_styles: list[tuple[str, StyleOptions]]) -> None:
    """Pre-render previews in a background thread so clicking a preset is instant."""
    def run():
        with _lock:
            for name, style in names_and_styles:
                try:
                    render(style, "hi" if name in HINDI_PRESETS else "en")
                except Exception:  # a failed warm-up only means that preview renders on demand
                    log.exception("Preset preview warm-up failed for %s", name)
    threading.Thread(target=run, name="preset-preview-warmup", daemon=True).start()
