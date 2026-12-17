
import pytest

from subtitler import config, fonts
from tests.conftest import requires_ffmpeg


def test_registry_loads_all_curated_fonts():
    reg = fonts.load_fonts()
    assert len(reg) >= 45
    assert all(f.path.exists() and f.family for f in reg.values())


def test_script_detection():
    reg = fonts.load_fonts()
    assert reg["Mukta"].devanagari and reg["Mukta"].latin
    assert reg["Bangers"].latin and not reg["Bangers"].devanagari
    assert reg["Noto Sans Devanagari"].devanagari and not reg["Noto Sans Devanagari"].latin


def test_fonts_for_filters_by_script():
    dev = fonts.fonts_for(needs_devanagari=True, needs_latin=False)
    assert dev and all(f.devanagari for f in dev)
    assert "Bangers" not in {f.label for f in dev}
    latin = fonts.fonts_for(needs_devanagari=False)
    assert "Noto Sans Devanagari" not in {f.label for f in latin}


def test_prepare_fonts_dir_contains_only_renamed_copy(tmp_path):
    f = fonts.get_font("Roboto")
    d = fonts.prepare_fonts_dir(f, tmp_path / "fonts")
    files = list(d.iterdir())
    assert len(files) == 1
    from fontTools.ttLib import TTFont
    assert TTFont(str(files[0]))["name"].getBestFamilyName() == f.render_family


def test_unknown_font():
    with pytest.raises(KeyError):
        fonts.get_font("Comic Sans 3000")


@requires_ffmpeg
def test_libass_selects_every_font_from_our_files():
    """Regression: libass silently fell back to system fonts (Helvetica / macOS Mukta Regular)."""
    from scripts.check_fonts import selected_font_file
    bad = {f.label: pick for f in fonts.load_fonts().values()
           if f.render_family.replace(" ", "-") not in (pick := selected_font_file(f))}
    assert not bad


# ---- licensing: only redistributable fonts may be committed

def _font_entries():
    import json
    return json.loads(config.FONTS_JSON_PATH.read_text(encoding="utf-8"))["fonts"]


def _top_folder(entry):
    return "/".join(entry["file"].split("/")[:2])


def test_every_bundled_font_ships_with_its_licence():
    for e in _font_entries():
        assert {"label", "file", "license", "bundled"} <= set(e), e
        if e["bundled"]:
            folder = config.FONTS_DIR / _top_folder(e)
            names = [p.name.lower() for p in folder.rglob("*") if p.is_file()]
            assert any(k in n for n in names for k in ("ofl", "licen", "readme")), f"no licence file for {e['label']}"


@pytest.mark.parametrize("ignore_file", [".gitignore", ".dockerignore"])
def test_local_only_fonts_are_never_published(ignore_file):
    rules = (config.ROOT / ignore_file).read_text().splitlines()
    for e in _font_entries():
        rule = f"resources/fonts/{_top_folder(e)}/"
        assert (rule in rules) == (not e["bundled"]), f"{ignore_file}: {e['label']}"


def test_presets_and_defaults_only_use_bundled_fonts():
    from subtitler.style import BUILTIN_PRESETS, StyleOptions, get_preset
    bundled = {e["label"] for e in _font_entries() if e["bundled"]}
    assert StyleOptions().font in bundled
    for name in BUILTIN_PRESETS:
        assert get_preset(name).font in bundled, name


def test_missing_local_only_fonts_are_skipped(tmp_path):
    import json
    good = next(e for e in _font_entries() if e["bundled"])
    registry = tmp_path / "fonts.json"
    registry.write_text(json.dumps({"fonts": [good, {"label": "Gone", "file": "nope/Gone.ttf",
                                                       "license": "x", "bundled": False}]}))
    loaded = fonts.load_fonts.__wrapped__(registry, config.FONTS_DIR)
    assert list(loaded) == [good["label"]]


def test_bundled_folders_contain_no_unused_font_files():
    used = {(config.FONTS_DIR / e["file"]).resolve() for e in _font_entries()}
    for e in _font_entries():
        if e["bundled"]:
            for f in (config.FONTS_DIR / _top_folder(e)).rglob("*"):
                if f.suffix.lower() in (".ttf", ".otf"):
                    assert f.resolve() in used, f"unused font file: {f}"
