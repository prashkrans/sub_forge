import pytest
import gradio as gr

import app
from subtitler.style import StyleOptions


def test_ui_builds_and_controls_match_style_fields():
    demo = app.build_ui()  # build_ui asserts the control list matches StyleOptions
    assert isinstance(demo, gr.Blocks)


def test_apply_preset_falls_back_to_devanagari_font_for_hindi():
    job = {"segments": [[{"start": 0, "end": 100, "text": "नमस्ते"}]]}
    current = list(StyleOptions().to_dict().values())
    values = app.apply_preset("Karaoke", job, "नमस्ते", *current)
    out = dict(zip(StyleOptions.keys(), values))
    assert out["word_effect"] == "Karaoke" and out["font"] == app.DEFAULT_DEVANAGARI_FONT


def test_apply_preset_keeps_output_script_and_quality():
    current = StyleOptions(output_script="Roman (Hinglish)", video_quality="Best").to_dict()
    values = app.apply_preset("Classic", None, "", *current.values())
    out = dict(zip(StyleOptions.keys(), values))
    assert out["output_script"] == "Roman (Hinglish)" and out["video_quality"] == "Best"


def test_font_choices_follow_script():
    job = {"segments": []}
    hindi = [f.label for f in app._font_choices(job, "नमस्ते दोस्तों", "As transcribed")]
    assert "Mukta" in hindi and "Bangers" not in hindi
    roman = [f.label for f in app._font_choices(job, "नमस्ते", "Roman (Hinglish)")]
    assert "Bangers" in roman and "Noto Sans Devanagari" not in roman


def test_help_page_is_routed_and_covers_every_effect():
    from subtitler.help_text import help_markdown
    from subtitler.style import ENTRANCES, EXITS, WORD_EFFECTS
    text = help_markdown()
    for name in [*WORD_EFFECTS, *ENTRANCES[1:], *EXITS[1:]]:
        assert f"**{name}**" in text, name
    assert "SubForge" in text


def test_preset_export_import_and_reset_handlers(isolated_dirs, monkeypatch):
    import json
    from pathlib import Path
    from subtitler import style
    monkeypatch.setattr(app.gr, "Info", lambda *a, **k: None)
    monkeypatch.setattr(app.gr, "Warning", lambda *a, **k: None)
    style.save_user_preset("Café Look", StyleOptions(font_size=88))
    upd = app.do_export_selected("★ Café Look")
    path = Path(upd["value"])
    assert path.name == "subforge-preset-caf-look.json" and upd["visible"]
    assert list(json.loads(path.read_text())["presets"]) == ["Café Look"]

    with pytest.raises(app.gr.Error):
        app.do_export_selected("Classic")  # built-in presets can't be exported

    assert app.do_reset_ask()[0]["visible"] is True
    radio, confirm, file = app.do_reset_confirm("★ Café Look")
    assert radio["value"] == "Classic" and radio["choices"] == list(style.BUILTIN_PRESETS)
    assert confirm["visible"] is False and file["visible"] is False

    radio = app.do_import(str(path), "Classic")
    assert "★ Café Look" in radio["choices"] and radio["value"] == "Classic"
    assert style.get_preset("★ Café Look").font_size == 88
