import re

import pytest

from subtitler import ass
from subtitler.ass import Canvas, Line, ass_time, build_ass, canvas_for, escape_text, group_lines
from subtitler.models import Word
from subtitler.style import ALIGNMENTS, ENTRANCES, EXITS, LINE_EFFECTS, WORD_EFFECTS, StyleOptions


def test_ass_time():
    assert ass_time(0) == "0:00:00.00"
    assert ass_time(3_723_456) == "1:02:03.45"
    assert ass_time(-5) == "0:00:00.00"


@pytest.mark.parametrize("w,h,expected", [(1920, 1080, 1920), (720, 1280, 608), (3840, 2160, 1920)])
def test_canvas_is_1080_tall(w, h, expected):
    c = canvas_for(w, h)
    assert (c.width, c.height) == (expected, 1080)


def test_escape_text():
    assert escape_text("a{b}c\\N") == "a(b)c/N"


# ---- grouping

def test_group_respects_max_words(words):
    lines = group_lines(words, max_words=2, max_chars=100)
    assert all(len(l.words) <= 2 for l in lines)
    assert [w.text for l in lines for w in l.words] == [w.text for w in words]


def test_group_breaks_after_sentence_end(words):
    lines = group_lines(words, max_words=10, max_chars=100)
    assert lines[0].text == "Hello everyone."


def test_group_breaks_on_long_pause(words):
    lines = group_lines(words, max_words=10, max_chars=100)
    assert lines[-1].text == "subtitles"  # 1.6 s silence before it


def test_group_respects_max_chars_but_never_empty():
    ws = [Word(0, 100, "supercalifragilistic"), Word(100, 200, "is"), Word(200, 300, "long")]
    lines = group_lines(ws, max_words=10, max_chars=8)
    assert lines[0].text == "supercalifragilistic"
    assert all(l.words for l in lines)


def test_lines_never_overlap_and_linger(words):
    lines = group_lines(words, max_words=2, max_chars=100)
    for a, b in zip(lines, lines[1:]):
        assert a.end <= b.start
    assert lines[-1].end == words[-1].end + ass.LINGER_MS


# ---- document structure

def _doc(style: StyleOptions, lines=None, canvas=Canvas(1920)):
    lines = lines or [Line(0, 1500, [Word(0, 500, "one"), Word(500, 1000, "two"), Word(1000, 1500, "three")])]
    return build_ass(lines, style, canvas, "SubFont test")


def _dialogues(doc):
    return [l for l in doc.splitlines() if l.startswith("Dialogue:")]


def test_header_and_style():
    doc = _doc(StyleOptions(font_size=80, alignment="Top Left", margin_h=30, margin_v=40), canvas=Canvas(608))
    assert "PlayResX: 608" in doc and "PlayResY: 1080" in doc and "ScaledBorderAndShadow: yes" in doc
    style = next(l for l in doc.splitlines() if l.startswith("Style: Default"))
    fields = style.split(":", 1)[1].split(",")
    assert fields[1] == "SubFont test" and fields[2] == "80"
    assert fields[18] == str(ALIGNMENTS["Top Left"]) and fields[19:22] == ["30", "30", "40"]


def test_box_behind_line_uses_border_style_3():
    style = next(l for l in _doc(StyleOptions(border_style="Box behind line")).splitlines() if l.startswith("Style:"))
    assert style.split(",")[15] == "3"


def _balanced(text):
    depth = 0
    for ch in text:
        depth += {"{": 1, "}": -1}.get(ch, 0)
        if depth not in (0, 1):
            return False
    return depth == 0


@pytest.mark.parametrize("effect", WORD_EFFECTS)
@pytest.mark.parametrize("entrance,exit", [("None", "None"), *zip(ENTRANCES[1:], EXITS[1:] * 3)])
def test_every_word_effect_produces_well_formed_lines(effect, entrance, exit):
    doc = _doc(StyleOptions(word_effect=effect, line_effects=list(LINE_EFFECTS), entrance=entrance, exit=exit))
    dialogues = _dialogues(doc)
    assert dialogues
    for d in dialogues:
        text = d.split(",", 9)[9]
        assert _balanced(text), text
        assert re.sub(r"\{[^}]*\}", "", text).replace(" ", "") == "onetwothree"


def test_karaoke_durations_cover_the_line_and_swap_colors():
    s = StyleOptions(word_effect="Karaoke", karaoke_mode="Smooth Fill", primary_color="#FFFFFF",
                     highlight_color="#FF0000")
    doc = _doc(s)
    text = _dialogues(doc)[0]
    assert re.findall(r"\\kf(\d+)", text) == ["50", "50", "50"]
    style = next(l for l in doc.splitlines() if l.startswith("Style: Default")).split(",")
    assert style[3] == "&H000000FF" and style[4] == "&H00FFFFFF"  # primary = sung (red), secondary = white


def test_karaoke_includes_gaps_between_words():
    line = Line(0, 2000, [Word(0, 300, "a"), Word(1000, 1500, "b")])
    text = _dialogues(_doc(StyleOptions(word_effect="Karaoke"), [line]))[0]
    assert re.findall(r"\\kf(\d+)", text) == ["100", "50"]


def test_pop_times_are_relative_to_line_start():
    line = Line(10_000, 11_000, [Word(10_000, 10_400, "a"), Word(10_400, 11_000, "b")])
    text = _dialogues(_doc(StyleOptions(word_effect="Pop", word_scale=140), [line]))[0]
    assert "\\t(400,550,\\fscx140\\fscy140)" in text


def test_glow_and_box_add_layers():
    doc = _doc(StyleOptions(word_effect="Box Highlight", line_effects=["Glow"]))
    layers = [d.split(",")[0].split(": ")[1] for d in _dialogues(doc)]
    assert layers == ["0", "1", "2"]
    assert "Style: Box," in doc
    box = _dialogues(doc)[0]
    assert ",Box," in box and "\\3a&H00&" in box


def test_slide_up_moves_to_alignment_anchor():
    s = StyleOptions(entrance="Slide Up", alignment="Bottom Right", margin_h=50, margin_v=100)
    text = _dialogues(_doc(s))[0]
    m = re.search(r"\\move\((\d+),(\d+),(\d+),(\d+)", text)
    x1, y1, x2, y2 = map(int, m.groups())
    assert (x2, y2) == (1920 - 50, 1080 - 100) and x1 == x2 and y1 > y2


def test_typewriter_keeps_devanagari_conjuncts_whole():
    assert ass._graphemes("स्पोर्ट्स") == ["स्पो", "र्ट्स"]
    assert ass._graphemes("दिखता") == ["दि", "ख", "ता"]
    assert ass._graphemes("Hey") == ["H", "e", "y"]


def test_user_text_cannot_inject_tags():
    line = Line(0, 1000, [Word(0, 1000, "{\\pos(0,0)}hack")])
    text = _dialogues(_doc(StyleOptions(), [line]))[0]
    assert "\\pos" not in text


def _tag_count(text, tag):
    return len(re.findall(re.escape(tag) + r"\(", text))


@pytest.mark.parametrize("entrance", ENTRANCES)
@pytest.mark.parametrize("exit", EXITS)
def test_at_most_one_move_and_clip_per_line(entrance, exit):
    text = _dialogues(_doc(StyleOptions(entrance=entrance, exit=exit)))[0]
    assert _tag_count(text, "\\move") <= 1
    assert len(re.findall(r"\\clip\(", text)) - len(re.findall(r"\\t\([^()]*\\clip\(", text)) <= 1


def test_wipe_in_and_out_share_one_clip():
    text = _dialogues(_doc(StyleOptions(entrance="Wipe In", exit="Wipe Out", anim_ms=200)))[0].split(",", 9)[9]
    assert text.startswith("{\\clip(0,0,0,1080)\\t(0,200,\\clip(0,0,1920,1080))\\t(")
    assert "\\clip(1920,0,1920,1080))" in text


def test_exit_comes_after_word_tags_so_it_wins():
    line = Line(0, 1000, [Word(0, 500, "a"), Word(500, 1000, "b")])
    text = _dialogues(_doc(StyleOptions(word_effect="Pop", exit="Shrink Out", anim_ms=200), [line]))[0]
    parts = [p for p in re.findall(r"\{([^}]*)\}", text) if p]
    assert len(parts) == 2
    for part in parts:
        assert part.endswith("\\t(800,1000,\\fscx0\\fscy0)")


def test_animation_never_takes_more_than_half_the_line():
    line = Line(0, 300, [Word(0, 300, "a")])
    text = _dialogues(_doc(StyleOptions(entrance="Zoom Down", exit="Fold Out", anim_ms=500), [line]))[0]
    assert "\\t(0,150,0.5,\\fscx100\\fscy100)" in text and "\\t(150,300,\\fscy0)" in text


def test_blur_in_returns_to_glow_blur_on_glow_layer():
    doc = _doc(StyleOptions(entrance="Blur In", line_effects=["Glow"], glow_strength=10, anim_ms=200))
    glow, text = _dialogues(doc)
    assert "\\bord0\\blur14\\t(0,200,\\blur8)\\t(140,200,\\bord10)" in glow
    assert "\\bord0\\blur14\\t(0,200,\\blur0)\\t(140,200,\\bord4)" in text


def test_spotlight_dims_inactive_words():
    line = Line(0, 1000, [Word(0, 500, "a"), Word(500, 1000, "b")])
    s = StyleOptions(word_effect="Spotlight", spotlight_dim=50, text_opacity=100, color_active_word=False)
    text = _dialogues(_doc(s, [line]))[0]
    assert "\\1a&H80&" in text  # 50% opacity while inactive
    assert "\\t(500,501,\\1a&H00&" in text


def test_italic_sets_style_flag():
    style = next(l for l in _doc(StyleOptions(italic=True)).splitlines() if l.startswith("Style: Default"))
    assert style.split(",")[8] == "-1"
