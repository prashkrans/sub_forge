import pytest

from subtitler import scripts
from subtitler.models import Word


def fake_roman(core):
    return {"नमस्ते": "namaste", "दोस्तों": "doston"}.get(core, "x")


def fake_dev(core):
    return {"video": "वीडियो"}.get(core, "य")


@pytest.mark.parametrize("word,expected", [
    ('"hello!"', ('"', "hello", '!"')), ("नमस्ते,", ("", "नमस्ते", ",")), ("...", ("...", "", "")),
    ("don't", ("", "don't", "")),
])
def test_split_punct(word, expected):
    assert scripts.split_punct(word) == expected


def test_roman_only_touches_devanagari_and_keeps_punctuation():
    kw = dict(to_roman=fake_roman, to_devanagari=fake_dev)
    assert scripts.convert_word("नमस्ते,", "Roman (Hinglish)", **kw) == "namaste,"
    assert scripts.convert_word("video", "Roman (Hinglish)", **kw) == "video"
    assert scripts.convert_word("दोस्तों", "Roman (Hinglish)", uppercase=True, **kw) == "DOSTON"


def test_devanagari_only_touches_latin():
    kw = dict(to_roman=fake_roman, to_devanagari=fake_dev)
    assert scripts.convert_word("video?", "Devanagari", **kw) == "वीडियो?"
    assert scripts.convert_word("नमस्ते", "Devanagari", **kw) == "नमस्ते"
    assert scripts.convert_word("235", "Devanagari", **kw) == "235"


def test_as_transcribed_is_identity_except_case():
    assert scripts.convert_word("Hello नमस्ते", "As transcribed") == "Hello नमस्ते"
    assert scripts.convert_word("hello", "As transcribed", uppercase=True) == "HELLO"


def test_words_needing_model():
    ws = [Word(0, 1, "नमस्ते,"), Word(1, 2, "video"), Word(2, 3, "नमस्ते")]
    assert scripts.words_needing_model(ws, "Roman (Hinglish)") == {"नमस्ते"}
    assert scripts.words_needing_model(ws, "Devanagari") == {"video"}
    assert scripts.words_needing_model(ws, "As transcribed") == set()


def test_hinglish_fixes_are_lowercase_ascii():
    assert all(k == k.lower() and v.isascii() for k, v in scripts.HINGLISH_FIXES.items())


@pytest.mark.slow
def test_real_ai4bharat_models():
    assert scripts.devanagari_to_roman("नमस्ते") == "namaste"
    assert scripts.DEVANAGARI_RE.search(scripts.latin_to_devanagari("computer"))
