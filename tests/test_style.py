import pytest

from subtitler import fonts, style
from subtitler.style import (ALIGNMENTS, BORDER_STYLES, ENTRANCES, EXITS, KARAOKE_MODES, LINE_EFFECTS,
                             OUTPUT_SCRIPTS,
                             VIDEO_QUALITIES, WORD_EFFECTS, StyleOptions)


def test_from_dict_coerces_ui_values_and_ignores_unknown():
    s = StyleOptions.from_dict({"font_size": "80.4", "bold": "true", "uppercase": 0, "letter_spacing": "2",
                                "line_effects": ("Fade",), "nonsense": 1, "font": None})
    assert s.font_size == 80 and s.bold is True and s.uppercase is False and s.letter_spacing == 2.0
    assert s.line_effects == ["Fade"] and s.font == StyleOptions().font


def test_roundtrip():
    s = StyleOptions(font="Mukta", line_effects=["Glow"])
    assert StyleOptions.from_dict(s.to_dict()) == s


@pytest.mark.parametrize("name", list(style.BUILTIN_PRESETS))
def test_builtin_presets_are_valid(name):
    s = style.get_preset(name)
    assert set(style.BUILTIN_PRESETS[name]) <= set(StyleOptions.keys())
    assert s.font in fonts.load_fonts()
    assert s.output_script in OUTPUT_SCRIPTS and s.border_style in BORDER_STYLES
    assert s.alignment in ALIGNMENTS and s.word_effect in WORD_EFFECTS
    assert s.karaoke_mode in KARAOKE_MODES and s.video_quality in VIDEO_QUALITIES
    assert set(s.line_effects) <= set(LINE_EFFECTS)
    assert s.entrance in ENTRANCES and s.exit in EXITS


def test_user_preset_lifecycle(isolated_dirs):
    label = style.save_user_preset("  Mine ", StyleOptions(font_size=99))
    assert label == "★ Mine" and label in style.list_presets()
    assert style.get_preset(label).font_size == 99
    style.delete_user_preset(label)
    assert label not in style.list_presets()


def test_cannot_delete_builtin_or_save_unnamed():
    with pytest.raises(ValueError):
        style.delete_user_preset("Classic")
    with pytest.raises(ValueError):
        style.save_user_preset("  ", StyleOptions())


# ---- export / import / reset

def _export_bytes(names=None):
    import json
    return json.dumps(style.export_user_presets(names)).encode()


def test_export_import_roundtrip_to_another_instance(isolated_dirs, tmp_path):
    style.save_user_preset("Mine", StyleOptions(font="Mukta", word_effect="Spotlight", entrance="Blur In"))
    style.save_user_preset("Other", StyleOptions(font_size=90))
    data = _export_bytes(["★ Mine"])
    other = tmp_path / "other_machine.json"
    labels, notes = style.import_user_presets(data, path=other)
    assert labels == ["★ Mine"] and notes == []
    got = style.get_preset("★ Mine", path=other)
    assert got == style.get_preset("★ Mine")
    assert style.list_presets(path=other) == list(style.BUILTIN_PRESETS) + ["★ Mine"]


def test_export_requires_custom_presets(isolated_dirs):
    with pytest.raises(ValueError):
        style.export_user_presets()
    with pytest.raises(ValueError):
        style.export_user_presets(["Classic"])


def test_import_conflicts_and_duplicates(isolated_dirs):
    style.save_user_preset("Mine", StyleOptions(font_size=80))
    data = _export_bytes()
    labels, notes = style.import_user_presets(data)  # identical -> skipped
    assert labels == [] and "already here" in notes[0]
    style.save_user_preset("Mine", StyleOptions(font_size=99))  # now differs from the file
    labels, notes = style.import_user_presets(data)
    assert labels == ["★ Mine (imported)"] and style.get_preset("★ Mine (imported)").font_size == 80
    labels, _ = style.import_user_presets(data)  # importing again doesn't pile up copies
    assert labels == []


def test_import_replaces_unusable_values_with_defaults(isolated_dirs):
    import json
    raw = json.dumps({"format": "subforge-presets", "version": 1, "presets": {
        "  Weird   name ": {"font": "Comic Sans Nowhere", "word_effect": "Explode", "primary_color": "nope",
                            "line_effects": ["Glow", "Sparkles"], "font_size": 70, "unknown_key": 1},
        "Broken": "not a dict",
    }})
    labels, notes = style.import_user_presets(raw)
    assert labels == ["★ Weird name"]
    s = style.get_preset("★ Weird name")
    d = StyleOptions()
    assert (s.font, s.word_effect, s.primary_color) == (d.font, d.word_effect, d.primary_color)
    assert s.line_effects == ["Glow"] and s.font_size == 70
    assert any("Broken" in n for n in notes) and any("Comic Sans" in n for n in notes)


def test_import_accepts_plain_user_presets_file(isolated_dirs):
    import json
    labels, _ = style.import_user_presets(json.dumps({"Copied": {"entrance": "Pop In", "line_effects": ["Fade"]}}))
    s = style.get_preset(labels[0])
    assert s.entrance == "Pop In" and s.line_effects == ["Fade"]


@pytest.mark.parametrize("raw", [b"not json", b"[1,2]", b"{}", b'{"format": "something-else", "presets": {"a": {}}}',
                                 b'{"format": "subforge-presets", "version": 99, "presets": {"a": {}}}',
                                 b" " * (style.MAX_IMPORT_BYTES + 1)])
def test_import_rejects_bad_files(isolated_dirs, raw):
    with pytest.raises(ValueError):
        style.import_user_presets(raw)


def test_reset_erases_only_custom_presets(isolated_dirs):
    style.save_user_preset("A", StyleOptions())
    style.save_user_preset("B", StyleOptions())
    assert style.reset_user_presets() == 2
    assert style.list_presets() == list(style.BUILTIN_PRESETS)
    assert style.reset_user_presets() == 0
