import pytest

from subtitler.colors import ass_color, ass_inline_color, opacity_to_alpha, parse_color


@pytest.mark.parametrize("value,expected", [
    ("#FF8000", (255, 128, 0)), ("#f80", (255, 136, 0)), ("ff8000", (255, 128, 0)),
    ("#FF800080", (255, 128, 0)), ("rgb(255, 128, 0)", (255, 128, 0)), ("rgba(255,128,0,0.5)", (255, 128, 0)),
    ("rgba(300, -5, 10.6, 1)", (255, 0, 11)),
])
def test_parse_color(value, expected):
    assert parse_color(value) == expected


@pytest.mark.parametrize("bad", ["", "red", "#12", "#GGGGGG"])
def test_parse_color_rejects_garbage(bad):
    with pytest.raises(ValueError):
        parse_color(bad)


def test_ass_color_is_bgr_with_alpha():
    assert ass_color("#FF8000") == "&H000080FF"
    assert ass_color("#FF8000", 0) == "&HFF0080FF"
    assert ass_inline_color("#112233") == "&H332211&"


@pytest.mark.parametrize("opacity,alpha", [(100, "00"), (0, "FF"), (50, "80"), (150, "00"), (-1, "FF")])
def test_opacity_to_alpha(opacity, alpha):
    assert opacity_to_alpha(opacity) == alpha
