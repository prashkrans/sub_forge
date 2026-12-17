"""Whisper transcription with model caching and Apple Silicon (MPS) support."""
from __future__ import annotations

import logging
import os
import threading
from functools import lru_cache

from . import config
from .models import Segments, Word

log = logging.getLogger(__name__)

LANGUAGES = {"Auto-detect": None, "English": "en", "Hindi": "hi"}
_lock = threading.Lock()


def pick_device() -> str:
    import torch
    forced = os.environ.get("WHISPER_DEVICE")
    if forced:
        return forced
    if torch.cuda.is_available():
        return "cuda"
    if torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def _patch_whisper_for_mps():
    # whisper.timing.dtw calls .double() while the tensor is still on the GPU; MPS has no float64 support
    import whisper.timing as timing
    if not getattr(timing, "_mps_patched", False):
        timing.dtw = lambda x: timing.dtw_cpu(x.cpu().double().numpy())
        timing._mps_patched = True


@lru_cache(maxsize=2)
def load_model(name: str, device: str):
    import whisper
    if device == "mps":
        _patch_whisper_for_mps()
    log.info("Loading whisper model %s on %s", name, device)
    return whisper.load_model(name, device=device)


def resolve_model(name: str, translate: bool) -> str:
    if translate and name in ("turbo", "large-v3-turbo"):
        return config.TRANSLATION_MODEL
    return name


def result_to_segments(result: dict) -> Segments:
    segments: Segments = []
    for seg in result.get("segments", []):
        words = []
        for w in seg.get("words", []):
            text = w["word"].strip()
            if not text:
                continue
            start, end = int(round(w["start"] * 1000)), int(round(w["end"] * 1000))
            words.append(Word(start, max(end, start + 1), text))
        if words:
            segments.append(words)
    return segments


def transcribe(media_path: str, model_name: str = config.WHISPER_MODEL, language: str = "Auto-detect",
               translate: bool = False) -> tuple[Segments, str]:
    """Return (segments, detected_language). Whisper decodes audio straight from the video via ffmpeg."""
    model_name = resolve_model(model_name, translate)
    device = pick_device()
    kwargs = dict(task="translate" if translate else "transcribe", word_timestamps=True,
                  language=LANGUAGES.get(language), verbose=False)
    with _lock:  # one transcription at a time; the model is shared
        try:
            model = load_model(model_name, device)
            result = model.transcribe(media_path, fp16=device != "cpu", **kwargs)
        except Exception:
            if device == "cpu":
                raise
            log.exception("Transcription on %s failed, retrying on CPU", device)
            model = load_model(model_name, "cpu")
            result = model.transcribe(media_path, fp16=False, **kwargs)
    return result_to_segments(result), result.get("language", "")
