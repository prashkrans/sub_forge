"""Colour helpers. ASS colours are &HAABBGGRR where AA is transparency (00 = opaque, FF = invisible)."""
import re

_RGB_FUNC = re.compile(r"rgba?\(\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)(?:\s*,\s*([\d.]+))?\s*\)", re.I)


def parse_color(value: str) -> tuple[int, int, int]:
    """Parse '#RRGGBB', '#RGB', '#RRGGBBAA', 'rgb(r,g,b)' or 'rgba(r,g,b,a)' into an (r, g, b) tuple."""
    if not value:
        raise ValueError("Empty colour")
    v = value.strip()
    m = _RGB_FUNC.fullmatch(v)
    if m:
        return tuple(max(0, min(255, round(float(m.group(i))))) for i in (1, 2, 3))
    v = v.lstrip("#")
    if len(v) == 3:
        v = "".join(c * 2 for c in v)
    if len(v) in (6, 8) and re.fullmatch(r"[0-9a-fA-F]+", v):
        return int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16)
    raise ValueError(f"Unrecognised colour: {value!r}")


def opacity_to_alpha(opacity_percent: float) -> str:
    """100% opacity -> '00', 0% -> 'FF'."""
    opacity = max(0.0, min(100.0, float(opacity_percent)))
    return f"{round((1 - opacity / 100) * 255):02X}"


def ass_color(value: str, opacity_percent: float = 100) -> str:
    """Style-section colour: &HAABBGGRR."""
    r, g, b = parse_color(value)
    return f"&H{opacity_to_alpha(opacity_percent)}{b:02X}{g:02X}{r:02X}"


def ass_inline_color(value: str) -> str:
    """Override-tag colour body (for \\1c, \\3c ...): &HBBGGRR&."""
    r, g, b = parse_color(value)
    return f"&H{b:02X}{g:02X}{r:02X}&"
