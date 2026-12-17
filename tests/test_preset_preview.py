import pytest

import app
from subtitler import media, preset_preview, style
from subtitler.style import StyleOptions


@pytest.mark.parametrize("name,transcript,script,expected", [
    ("Classic", "", "As transcribed", "en"),
    ("Hindi Reels", "", "As transcribed", "hi"),           # nothing transcribed: follow the preset
    ("Hindi Reels", "hello there", "As transcribed", "en"),  # transcribed: follow the user's text
    ("Classic", "नमस्ते दोस्तों", "As transcribed", "hi"),
    ("Classic", "", "Devanagari", "hi"),
    ("Hindi Reels", "नमस्ते", "Roman (Hinglish)", "en"),
])
def test_sample_language(name, transcript, script, expected):
    assert preset_preview.language_for(name, None, transcript, script) == expected


def test_render_is_cached_and_plays(isolated_dirs):
    first = preset_preview.render(style.get_preset("Karaoke"), "en")
    info = media.probe(first)
    assert (info.width, info.height) == (preset_preview.WIDTH, preset_preview.HEIGHT)
    assert abs(info.duration - preset_preview.SECONDS) < 0.3
    mtime = first.stat().st_mtime_ns
    assert preset_preview.render(style.get_preset("Karaoke"), "en") == first and first.stat().st_mtime_ns == mtime
    assert preset_preview.render(style.get_preset("Neon"), "en") != first
    assert not list(isolated_dirs.glob("preset_previews/work-*"))  # temp folders cleaned up


def test_hindi_sample_swaps_in_a_devanagari_font():
    fitted = preset_preview._fit_font(StyleOptions(font="Bangers"), "hi")
    assert fitted.font == "Mukta"
    assert preset_preview._fit_font(StyleOptions(font="Hind"), "hi").font == "Hind"


def test_prune_keeps_newest(isolated_dirs):
    d = isolated_dirs / "preset_previews"
    d.mkdir()
    for i in range(5):
        (d / f"preset-{i}.mp4").write_bytes(b"x")
    preset_preview.prune(max_files=2)
    assert len(list(d.glob("preset-*.mp4"))) == 2


def test_handler_respects_checkbox(isolated_dirs):
    off = app.do_preset_preview(False, "Classic", None, "", "As transcribed")
    assert off["visible"] is False
    on = app.do_preset_preview(True, "Classic", None, "", "As transcribed")
    assert on["visible"] is True and on["value"].endswith(".mp4") and "Classic" in on["label"]
