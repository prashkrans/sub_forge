"""Plain subtitle exports (.srt / .vtt) from grouped lines."""
from .ass import Line


def _timestamp(ms: int, sep: str) -> str:
    ms = max(0, int(ms))
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02}:{m:02}:{s:02}{sep}{ms:03}"


def to_srt(lines: list[Line]) -> str:
    blocks = [f"{i}\n{_timestamp(l.start, ',')} --> {_timestamp(l.end, ',')}\n{l.text}\n"
              for i, l in enumerate(lines, 1)]
    return "\n".join(blocks)


def to_vtt(lines: list[Line]) -> str:
    blocks = [f"{_timestamp(l.start, '.')} --> {_timestamp(l.end, '.')}\n{l.text}\n" for l in lines]
    return "WEBVTT\n\n" + "\n".join(blocks)
