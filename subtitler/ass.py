"""Build Advanced SubStation Alpha (.ass) subtitles from timed words and a StyleOptions.

Coordinates and sizes use a canvas that is always 1080 px tall (width follows the video's aspect ratio),
so a style looks the same on a 720p short and a 4K landscape video.
"""
from __future__ import annotations

from dataclasses import dataclass

import regex

from .colors import ass_color, ass_inline_color, opacity_to_alpha
from .models import Word
from .style import ALIGNMENTS, KARAOKE_MODES, COLORABLE_WORD_EFFECTS, StyleOptions

REF_HEIGHT = 1080
MAX_GAP_MS = 1000     # Start a new line after a pause longer than this
LINGER_MS = 250       # Keep a line on screen a little after its last word (never overlapping the next line)
MIN_LINE_MS = 300
SENTENCE_END = (".", "?", "!", "।", "॥")


@dataclass
class Canvas:
    width: int
    height: int = REF_HEIGHT


def canvas_for(video_width: int, video_height: int) -> Canvas:
    return Canvas(width=max(1, round(REF_HEIGHT * video_width / video_height)), height=REF_HEIGHT)


@dataclass
class Line:
    start: int
    end: int
    words: list[Word]

    @property
    def text(self) -> str:
        return " ".join(w.text for w in self.words)


# ---------------------------------------------------------------- grouping & timing

def group_lines(words: list[Word], max_words: int, max_chars: int, max_gap_ms: int = MAX_GAP_MS) -> list[Line]:
    """Greedy line building. A line always gets at least one word, even if that word alone exceeds max_chars."""
    lines: list[Line] = []
    current: list[Word] = []
    chars = 0
    for w in words:
        if current:
            prev = current[-1]
            new_chars = chars + 1 + len(w.text)
            if (
                len(current) >= max_words
                or new_chars > max_chars
                or w.start - prev.end > max_gap_ms
                or prev.text.endswith(SENTENCE_END)
            ):
                lines.append(Line(current[0].start, current[-1].end, current))
                current, chars = [], 0
        current.append(w)
        chars = len(w.text) if len(current) == 1 else chars + 1 + len(w.text)
    if current:
        lines.append(Line(current[0].start, current[-1].end, current))

    # Linger a bit, but never overlap the next line; guarantee a minimum on-screen time where possible
    for i, line in enumerate(lines):
        next_start = lines[i + 1].start if i + 1 < len(lines) else None
        end = max(line.end + LINGER_MS, line.start + MIN_LINE_MS)
        if next_start is not None and next_start > line.start:
            end = min(end, next_start)
        line.end = max(end, line.start + 1)
    return lines


def ass_time(ms: int) -> str:
    ms = max(0, int(ms))
    cs = ms // 10
    h, rem = divmod(cs, 360000)
    m, rem = divmod(rem, 6000)
    s, cs = divmod(rem, 100)
    return f"{h}:{m:02}:{s:02}.{cs:02}"


def escape_text(text: str) -> str:
    """Neutralise characters that ASS would interpret as override blocks or escapes."""
    return text.replace("\\", "/").replace("{", "(").replace("}", ")")


# ---------------------------------------------------------------- header / styles

STYLE_FORMAT = ("Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
                "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
                "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding")
EVENT_FORMAT = "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"


def _style_line(name, family, s: StyleOptions, *, primary, secondary, outline, back, border_style, outline_w, shadow):
    return (f"Style: {name},{family},{s.font_size},{primary},{secondary},{outline},{back},"
            f"{-1 if s.bold else 0},{-1 if s.italic else 0},0,0,100,100,{s.letter_spacing:g},0,{border_style},{outline_w:g},{shadow:g},"
            f"{ALIGNMENTS[s.alignment]},{s.margin_h},{s.margin_h},{s.margin_v},1")


def build_styles(s: StyleOptions, family: str) -> list[str]:
    text_c = ass_color(s.primary_color, s.text_opacity)
    karaoke = s.word_effect == "Karaoke"
    # For karaoke, PrimaryColour is the "sung" colour and SecondaryColour the "not yet sung" colour
    primary = ass_color(s.highlight_color, s.text_opacity) if karaoke else text_c
    secondary = text_c if karaoke else ass_color(s.highlight_color, s.text_opacity)
    styles = [_style_line(
        "Default", family, s, primary=primary, secondary=secondary,
        outline=ass_color(s.outline_color, s.outline_opacity), back=ass_color(s.shadow_color, s.shadow_opacity),
        border_style=3 if s.border_style == "Box behind line" else 1, outline_w=s.outline_width,
        shadow=s.shadow_depth,
    )]
    if s.word_effect == "Box Highlight":
        styles.append(_style_line(
            "Box", family, s, primary=text_c, secondary=text_c, outline=ass_color(s.box_color, 100),
            back="&HFF000000", border_style=3, outline_w=s.box_padding, shadow=0,
        ))
    return styles


def build_header(canvas: Canvas, title: str = "Subtitles") -> str:
    return "\n".join([
        "[Script Info]",
        f"Title: {title}",
        "ScriptType: v4.00+",
        f"PlayResX: {canvas.width}",
        f"PlayResY: {canvas.height}",
        "WrapStyle: 0",
        "ScaledBorderAndShadow: yes",
        "",
    ])


# ---------------------------------------------------------------- effects

def anchor_point(s: StyleOptions, canvas: Canvas) -> tuple[int, int]:
    an = ALIGNMENTS[s.alignment]
    col = (an - 1) % 3
    x = [s.margin_h, canvas.width // 2, canvas.width - s.margin_h][col]
    if an <= 3:
        y = canvas.height - s.margin_v
    elif an <= 6:
        y = canvas.height // 2
    else:
        y = s.margin_v
    return x, y


def _graphemes(word: str) -> list[str]:
    """Split into user-perceived characters, keeping Devanagari conjuncts (consonant + virama + consonant) whole."""
    clusters = regex.findall(r"\X", word)
    merged: list[str] = []
    for c in clusters:
        if merged and (merged[-1].endswith("्") or c.startswith("‍")):
            merged[-1] += c
        else:
            merged.append(c)
    return merged


GLOW_OPACITY = 81  # %, glow layer outline


@dataclass
class _LayerSpec:
    kind: str            # "box", "glow" or "text"
    style: str
    base_extra: str      # tags re-applied after every reset, specific to this layer
    visible_alpha: str   # alpha tags that make text visible on this layer
    dim_alpha: str = ""  # alpha tags for not-yet/no-longer spoken words (Spotlight)
    rest_blur: float = 0
    rest_bord: float = 0  # libass only blurs the outline when there is one, so blur effects drop it to 0
    hidden_alpha: str = "\\alpha&HFF&"


@dataclass
class _LineFx:
    event: str   # once per line (\fad, \move, \clip)
    enter: str   # re-applied after each word reset, before word tags
    exit: str    # re-applied after word tags, so exits win over word animations


def _alpha_tags(text_op: float, outline_op: float, shadow_op: float, factor: float = 100) -> str:
    f = factor / 100
    return (f"\\1a&H{opacity_to_alpha(text_op * f)}&\\3a&H{opacity_to_alpha(outline_op * f)}&"
            f"\\4a&H{opacity_to_alpha(shadow_op * f)}&")


def _line_fx(s: StyleOptions, canvas: Canvas, duration: int, layer: _LayerSpec) -> _LineFx:
    event, enter, exit_ = [], [], []
    W, H = canvas.width, canvas.height
    ms = max(1, min(s.anim_ms, duration // 2))
    x, y = anchor_point(s, canvas)
    rest_blur = f"{layer.rest_blur:g}"
    # libass blurs only the outline while there is one, so blur effects keep \\bord at 0 while blurred
    bord_back = f"\\t({ms * 7 // 10},{ms},\\bord{layer.rest_bord:g})"

    if "Fade" in s.line_effects:
        f = min(s.fade_ms, duration // 2)
        event.append(f"\\fad({f},{f})")
    if "Soft Edges" in s.line_effects:
        enter.append("\\be1")

    dy, dx = round(H * 0.04), round(W * 0.06)
    moves = {"Slide Up": (x, y + dy), "Slide Down": (x, y - dy), "Slide from Left": (x - dx, y),
             "Slide from Right": (x + dx, y)}
    clips = {"Wipe In": f"\\clip(0,0,0,{H})", "Wipe Down": f"\\clip(0,0,{W},0)",
             "Wipe from Center": f"\\clip({x},0,{x},{H})"}
    e = s.entrance
    if e in moves:
        event.append(f"\\move({moves[e][0]},{moves[e][1]},{x},{y},0,{ms})")
    elif e in clips:
        event.append(f"{clips[e]}\\t(0,{ms},\\clip(0,0,{W},{H}))")
    elif e == "Pop In":
        m = ms * 55 // 100
        enter.append(f"\\fscx70\\fscy70\\t(0,{m},\\fscx108\\fscy108)\\t({m},{ms},\\fscx100\\fscy100)")
    elif e == "Zoom Down":
        enter.append(f"\\fscx150\\fscy150\\t(0,{ms},0.5,\\fscx100\\fscy100)")
    elif e == "Unfold":
        enter.append(f"\\fscy0\\t(0,{ms},\\fscy100)")
    elif e == "Flip In":
        enter.append(f"\\frx-90\\t(0,{ms},\\frx0)")
    elif e == "Swing In":
        m = ms * 6 // 10
        enter.append(f"\\frz-12\\t(0,{m},\\frz4)\\t({m},{ms},\\frz0)")
    elif e == "Blur In":
        enter.append(f"\\bord0\\blur14\\t(0,{ms},\\blur{rest_blur}){bord_back}")
    elif e == "Tracking In":
        enter.append(f"\\fsp{s.letter_spacing + 14:g}\\t(0,{ms},0.6,\\fsp{s.letter_spacing:g})")

    t1 = duration - ms
    bord_off = f"\\t({t1},{t1 + ms * 3 // 10},\\bord0)"
    xt = s.exit
    if xt == "Shrink Out":
        exit_.append(f"\\t({t1},{duration},\\fscx0\\fscy0)")
    elif xt == "Zoom Out":
        exit_.append(f"{bord_off}\\t({t1},{duration},\\fscx140\\fscy140\\blur10)")
    elif xt == "Fold Out":
        exit_.append(f"\\t({t1},{duration},\\fscy0)")
    elif xt == "Flip Out":
        exit_.append(f"\\t({t1},{duration},\\frx90)")
    elif xt == "Blur Out":
        exit_.append(f"{bord_off}\\t({t1},{duration},\\blur14)")
    elif xt == "Wipe Out":
        if e not in clips:
            event.append(f"\\clip(0,0,{W},{H})")
        event.append(f"\\t({t1},{duration},\\clip({W},0,{W},{H}))")
    return _LineFx("".join(event), "".join(enter), "".join(exit_))


def _word_tags(s: StyleOptions, ws: int, we: int, layer: _LayerSpec) -> str:
    """Override tags for one word on a non-karaoke line; times are relative to the line start."""
    d = max(we - ws, 40)
    q1, mid, q3 = ws + d // 4, ws + d // 2, ws + 3 * d // 4
    eff = s.word_effect
    hl, base_c = ass_inline_color(s.highlight_color), ass_inline_color(s.primary_color)
    hidden, visible = layer.hidden_alpha, layer.visible_alpha
    tags = ""
    if eff == "Highlight Color" or (eff in COLORABLE_WORD_EFFECTS and s.color_active_word and layer.kind == "text"):
        tags += f"\\t({ws},{ws + 1},\\1c{hl})\\t({we},{we + 1},\\1c{base_c})"
    if eff == "Pop":
        sc = s.word_scale
        tags += f"\\t({ws},{q1},\\fscx{sc}\\fscy{sc})\\t({q3},{we},\\fscx100\\fscy100)"
    elif eff == "Bounce":
        tags += (f"\\t({ws},{q1},\\fscx90\\fscy120)\\t({q1},{mid},\\fscx108\\fscy94)"
                 f"\\t({mid},{we},\\fscx100\\fscy100)")
    elif eff == "Slam":
        land = ws + min(160, d)
        tags += f"{hidden}\\t({ws},{ws + 1},{visible}\\fscx170\\fscy170)\\t({ws + 1},{land},\\fscx100\\fscy100)"
    elif eff == "Rotate":
        tags += (f"\\t({ws},{q1},\\frx{s.rotation_x}\\fry{s.rotation_y}\\frz{s.rotation_z})"
                 f"\\t({q3},{we},\\frx0\\fry0\\frz0)")
    elif eff == "Shake":
        a, span = s.shake_strength, min(d, 400)
        steps = [a, -a, a / 2, -a / 2, 0]
        step = max(span // len(steps), 1)
        tags += "".join(f"\\t({ws + i * step},{ws + (i + 1) * step},\\frz{ang:g})" for i, ang in enumerate(steps))
    elif eff == "Flip Words":
        tags += f"{hidden}\\frx90\\t({ws},{ws + 1},{visible})\\t({ws},{ws + min(200, d)},\\frx0)"
    elif eff == "Box Highlight" and layer.kind == "box":
        tags += f"\\t({ws},{ws + 1},\\3a&H00&)\\t({we},{we + 1},\\3a&HFF&)"
    elif eff == "Spotlight" and layer.dim_alpha:
        tags += f"{layer.dim_alpha}\\t({ws},{ws + 1},{visible})\\t({we},{we + 1},{layer.dim_alpha})"
    elif eff == "Glow Word" and layer.kind == "text":
        ow = s.outline_width
        out_c, out_a = ass_inline_color(s.outline_color), opacity_to_alpha(s.outline_opacity)
        tags += (f"\\t({ws},{ws + min(80, d)},\\3c{hl}\\3a&H00&\\bord{ow + 5:g}\\blur5)"
                 f"\\t({we},{we + 120},\\3c{out_c}\\3a&H{out_a}&\\bord{ow:g}\\blur{layer.rest_blur:g})")
    elif eff == "Reveal":
        tags += f"{hidden}\\t({ws},{ws + 1},{visible})"
    elif eff == "Fade-in Words":
        tags += f"{hidden}\\t({ws},{ws + min(220, d)},{visible})"
    elif eff == "Blur-in Words":
        fade = min(250, d)
        tags += (f"{hidden}\\bord0\\blur10\\t({ws},{ws + fade},{visible}\\blur{layer.rest_blur:g})"
                 f"\\t({ws + fade * 7 // 10},{ws + fade},\\bord{layer.rest_bord:g})")
    return tags


def _line_text(line: Line, s: StyleOptions, fx: _LineFx, layer: _LayerSpec) -> str:
    # Layer extras first so entrance animations (e.g. Blur In) start from, and return to, this layer's values
    base = layer.base_extra + fx.enter
    words = line.words

    if s.word_effect == "Karaoke":
        tag = KARAOKE_MODES[s.karaoke_mode]
        parts = []
        for i, w in enumerate(words):
            start_cs = (w.start - line.start) // 10
            end_ms = words[i + 1].start if i + 1 < len(words) else w.end
            end_cs = (end_ms - line.start) // 10
            parts.append(f"{{\\{tag}{max(end_cs - start_cs, 1)}}}{escape_text(w.text)}")
        return f"{{{fx.event}{base}{fx.exit}}}" + " ".join(parts)

    if s.word_effect == "None":
        return f"{{{fx.event}{base}{fx.exit}}}" + escape_text(line.text)

    parts = []
    for w in words:
        ws, we = w.start - line.start, max(w.end - line.start, w.start - line.start + 40)
        if s.word_effect == "Typewriter":
            chars = _graphemes(escape_text(w.text))
            step = max((we - ws) // max(len(chars), 1), 1)
            parts.append("".join(
                f"{{\\r{base}{layer.hidden_alpha}\\t({ws + i * step},{ws + i * step + 1},{layer.visible_alpha})"
                f"{fx.exit}}}{c}"
                for i, c in enumerate(chars)
            ))
        else:
            parts.append(f"{{\\r{base}{_word_tags(s, ws, we, layer)}{fx.exit}}}{escape_text(w.text)}")
    # Spaces carry the base tags (no word animation) so e.g. a box never spans the gap between words
    sep = f"{{\\r{base}{fx.exit}}} " if s.word_effect == "Box Highlight" else " "
    return f"{{{fx.event}}}" + sep.join(parts)


def _layers(s: StyleOptions) -> list[tuple[int, _LayerSpec]]:
    dim = s.spotlight_dim
    layers: list[tuple[int, _LayerSpec]] = []
    if s.word_effect == "Box Highlight":
        layers.append((0, _LayerSpec("box", "Box", "\\1a&HFF&\\3a&HFF&", "\\3a&H00&")))
    if "Glow" in s.line_effects:
        g = s.glow_strength
        glow_a = opacity_to_alpha(GLOW_OPACITY)
        glow_extra = f"\\bord{g}\\blur{g * 0.8:g}\\shad0\\3c{ass_inline_color(s.glow_color)}\\1a&HFF&\\3a&H{glow_a}&"
        layers.append((1, _LayerSpec("glow", "Default", glow_extra, f"\\3a&H{glow_a}&",
                                     dim_alpha=f"\\3a&H{opacity_to_alpha(GLOW_OPACITY * dim / 100)}&",
                                     rest_blur=g * 0.8, rest_bord=g)))
    ops = (s.text_opacity, s.outline_opacity, s.shadow_opacity)
    layers.append((2, _LayerSpec("text", "Default", "", _alpha_tags(*ops), dim_alpha=_alpha_tags(*ops, dim),
                                 rest_bord=s.outline_width)))
    return layers


def build_events(lines: list[Line], s: StyleOptions, canvas: Canvas) -> list[str]:
    layers = _layers(s)
    events = []
    for line in lines:
        for layer_no, spec in layers:
            fx = _line_fx(s, canvas, line.end - line.start, spec)
            text = _line_text(line, s, fx, spec)
            events.append(f"Dialogue: {layer_no},{ass_time(line.start)},{ass_time(line.end)},{spec.style},,0,0,0,,{text}")
    return events


def build_ass(lines: list[Line], s: StyleOptions, canvas: Canvas, family: str, title: str = "Subtitles") -> str:
    return "\n".join([
        build_header(canvas, title),
        "[V4+ Styles]",
        STYLE_FORMAT,
        *build_styles(s, family),
        "",
        "[Events]",
        EVENT_FORMAT,
        *build_events(lines, s, canvas),
        "",
    ])
