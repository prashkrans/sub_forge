from subtitler.ass import Line
from subtitler.exports import to_srt, to_vtt
from subtitler.models import Word

LINES = [Line(0, 1500, [Word(0, 700, "Hello"), Word(700, 1500, "there")]),
         Line(3_661_001, 3_662_000, [Word(3_661_001, 3_662_000, "later")])]


def test_srt():
    assert to_srt(LINES) == ("1\n00:00:00,000 --> 00:00:01,500\nHello there\n\n"
                             "2\n01:01:01,001 --> 01:01:02,000\nlater\n")


def test_vtt():
    out = to_vtt(LINES)
    assert out.startswith("WEBVTT\n\n00:00:00.000 --> 00:00:01.500\nHello there\n")
    assert "01:01:01.001 --> 01:01:02.000\nlater" in out
