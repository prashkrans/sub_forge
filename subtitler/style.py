"""All user-facing styling options, their choices, and built-in / user presets."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

from . import config

# ---- Choices (these strings are shown in the UI) ----
OUTPUT_SCRIPTS = ["As transcribed", "Roman (Hinglish)", "Devanagari"]
BORDER_STYLES = ["Outline + Shadow", "Box behind line"]
ALIGNMENTS = {  # ASS \an numpad layout
    "Top Left": 7, "Top Center": 8, "Top Right": 9,
    "Middle Left": 4, "Middle Center": 5, "Middle Right": 6,
    "Bottom Left": 1, "Bottom Center": 2, "Bottom Right": 3,
}
# Line animations. Entrance/exit are single choices: ASS allows only one \\move and one \\clip per line.
ENTRANCES = [
    "None", "Slide Up", "Slide Down", "Slide from Left", "Slide from Right", "Pop In", "Zoom Down", "Unfold",
    "Flip In", "Swing In", "Blur In", "Wipe In", "Wipe Down", "Wipe from Center", "Tracking In",
]
EXITS = ["None", "Shrink Out", "Zoom Out", "Fold Out", "Flip Out", "Blur Out", "Wipe Out"]
LINE_EFFECTS = ["Fade", "Soft Edges", "Glow"]  # combinable extras
WORD_EFFECTS = [
    "None", "Karaoke", "Highlight Color", "Spotlight", "Glow Word", "Pop", "Bounce", "Slam", "Box Highlight",
    "Shake", "Rotate", "Flip Words", "Reveal", "Fade-in Words", "Blur-in Words", "Typewriter",
]
KARAOKE_MODES = {"Smooth Fill": "kf", "Instant": "k", "Outline Sweep": "ko"}
# Word effects that can also recolour the active word
COLORABLE_WORD_EFFECTS = {"Pop", "Bounce", "Slam", "Box Highlight", "Shake", "Rotate", "Flip Words",
                          "Spotlight"}
VIDEO_QUALITIES = {  # label -> (crf, x264 preset)
    "Best": (16, "medium"),
    "High": (19, "veryfast"),
    "Balanced": (23, "veryfast"),
    "Small file": (28, "veryfast"),
}


@dataclass
class StyleOptions:
    # Text / script
    output_script: str = "As transcribed"
    uppercase: bool = False
    # Font (sizes and distances are in pixels on a 1080px-tall canvas, so they look the same at any resolution)
    font: str = "Bangers"
    font_size: int = 72
    bold: bool = False
    italic: bool = False
    letter_spacing: float = 0
    # Colours
    primary_color: str = "#FFFFFF"
    highlight_color: str = "#FFE600"
    outline_color: str = "#000000"
    shadow_color: str = "#000000"
    text_opacity: int = 100
    outline_opacity: int = 100
    shadow_opacity: int = 60
    border_style: str = "Outline + Shadow"
    outline_width: float = 4
    shadow_depth: float = 2
    # Layout
    alignment: str = "Bottom Center"
    margin_h: int = 60
    margin_v: int = 90
    max_words_per_line: int = 4
    max_chars_per_line: int = 32
    # Line effects
    entrance: str = "None"
    exit: str = "None"
    anim_ms: int = 250
    line_effects: list = field(default_factory=list)
    fade_ms: int = 150
    glow_color: str = "#00E5FF"
    glow_strength: int = 10
    # Word effects
    word_effect: str = "None"
    karaoke_mode: str = "Smooth Fill"
    color_active_word: bool = True
    word_scale: int = 125
    box_color: str = "#FF2D55"
    box_padding: int = 10
    rotation_x: int = 0
    rotation_y: int = 0
    rotation_z: int = -8
    shake_strength: int = 4
    spotlight_dim: int = 35
    # Export
    video_quality: str = "High"

    @classmethod
    def keys(cls) -> list[str]:
        return [f.name for f in fields(cls)]

    @classmethod
    def from_dict(cls, data: dict) -> "StyleOptions":
        """Build from a (possibly partial) dict, coercing UI values to the right types and ignoring unknown keys."""
        base = cls()
        kwargs = {}
        for f in fields(cls):
            if f.name not in data or data[f.name] is None:
                continue
            default = getattr(base, f.name)
            value = data[f.name]
            if isinstance(default, bool):
                value = value if isinstance(value, bool) else str(value).lower() in ("1", "true", "yes", "on")
            elif isinstance(default, int):
                value = int(round(float(value)))
            elif isinstance(default, float):
                value = float(value)
            elif isinstance(default, list):
                value = list(value)
            else:
                value = str(value)
            kwargs[f.name] = value
        return cls(**kwargs)

    def to_dict(self) -> dict:
        return asdict(self)


BUILTIN_PRESETS: dict[str, dict] = {
    "Classic": dict(font="Roboto", font_size=60, primary_color="#FFFFFF", outline_width=3, shadow_depth=1,
                    max_words_per_line=7, max_chars_per_line=42, word_effect="None", line_effects=["Fade"]),
    "Shorts Pop": dict(font="Lilita One", font_size=82, uppercase=True, alignment="Middle Center",
                       max_words_per_line=2, max_chars_per_line=16, outline_width=6, shadow_depth=3,
                       highlight_color="#FFE600", word_effect="Pop", word_scale=125, entrance="Pop In"),
    "Karaoke": dict(font="Bangers", font_size=76, uppercase=True, primary_color="#FFFFFF",
                    highlight_color="#FFE600", word_effect="Karaoke", karaoke_mode="Smooth Fill",
                    max_words_per_line=5, line_effects=["Fade"]),
    "Boxed Highlight": dict(font="Poppins", font_size=64, uppercase=False, word_effect="Box Highlight",
                            box_color="#7C3AED", box_padding=12, color_active_word=False,
                            outline_width=3, shadow_depth=0, max_words_per_line=4),
    "Neon": dict(font="Monoton", font_size=64, uppercase=True, primary_color="#FFFFFF",
                 outline_color="#00E5FF", outline_width=2, shadow_depth=0, glow_color="#00E5FF",
                 glow_strength=14, line_effects=["Glow", "Fade"], word_effect="None", max_words_per_line=3),
    "Typewriter": dict(font="Space Mono", font_size=58, word_effect="Typewriter", outline_width=3,
                       shadow_depth=0, max_words_per_line=6, max_chars_per_line=36),
    "News Box": dict(font="Hind", font_size=58, border_style="Box behind line", outline_color="#000000",
                     outline_opacity=70, outline_width=12, shadow_depth=0, primary_color="#FFFFFF",
                     max_words_per_line=8, max_chars_per_line=44, entrance="Wipe In", exit="Wipe Out"),
    "Hindi Bold": dict(font="Mukta", font_size=74, primary_color="#FFE600",
                       outline_width=5, shadow_depth=2, word_effect="Pop", word_scale=118,
                       color_active_word=False, max_words_per_line=4, line_effects=["Fade"]),
    "Spotlight": dict(font="Poppins", font_size=70, uppercase=True, word_effect="Spotlight", spotlight_dim=35,
                      highlight_color="#FFE600", color_active_word=True, alignment="Middle Center",
                      max_words_per_line=4, max_chars_per_line=24, entrance="Slide Up", outline_width=4),
    "Slam": dict(font="Luckiest Guy", font_size=86, uppercase=True, word_effect="Slam", highlight_color="#FF3B30",
                 color_active_word=True, alignment="Middle Center", max_words_per_line=3,
                 max_chars_per_line=18, outline_width=6, shadow_depth=4, exit="Shrink Out"),
    "Cinematic": dict(font="Roboto", font_size=54, letter_spacing=2, primary_color="#F5F5F5", outline_width=0,
                      shadow_depth=3, shadow_opacity=80, max_words_per_line=8, max_chars_per_line=46,
                      entrance="Blur In", exit="Blur Out", anim_ms=350, line_effects=["Fade", "Soft Edges"]),
    "Glow Words": dict(font="Poppins", font_size=68, word_effect="Glow Word", highlight_color="#00E5FF",
                       outline_width=3, shadow_depth=0, max_words_per_line=4, entrance="Zoom Down"),
    # ---- Second set: each combines font, colours, layout, a line animation and a word effect
    "Podcast Clips": dict(font="Poppins", font_size=60, primary_color="#FFFFFF", highlight_color="#FFD60A",
                          border_style="Box behind line", outline_color="#111111", outline_opacity=72,
                          outline_width=14, shadow_depth=0, alignment="Bottom Center", margin_v=140,
                          max_words_per_line=6, max_chars_per_line=34, entrance="Slide Up", exit="Fold Out",
                          anim_ms=220, word_effect="Highlight Color", line_effects=["Fade"], fade_ms=120),
    "Viral Hook": dict(font="Bangers", font_size=108, uppercase=True, primary_color="#FFFFFF",
                       highlight_color="#39FF14", outline_width=8, shadow_depth=4, shadow_opacity=80,
                       alignment="Middle Center", max_words_per_line=2, max_chars_per_line=14, entrance="Pop In",
                       anim_ms=200, word_effect="Bounce", color_active_word=True),
    "Comic Book": dict(font="Bangers", font_size=84, uppercase=True, letter_spacing=1.5, primary_color="#111111",
                       highlight_color="#E10600", border_style="Box behind line", outline_color="#FFE600",
                       outline_width=12, shadow_color="#000000", shadow_depth=5, shadow_opacity=100,
                       alignment="Top Center", margin_v=120, max_words_per_line=4, max_chars_per_line=24,
                       entrance="Swing In", anim_ms=300, word_effect="Slam", color_active_word=True),
    "Retro Arcade": dict(font="Bungee", font_size=86, uppercase=True, primary_color="#FFD400",
                         highlight_color="#00F0FF", outline_color="#FF2D95", outline_width=4, shadow_depth=0,
                         glow_color="#FF2D95", glow_strength=10, line_effects=["Glow"], entrance="Tracking In",
                         exit="Flip Out", anim_ms=300, word_effect="Reveal", max_words_per_line=4,
                         max_chars_per_line=22),
    "Horror Night": dict(font="Creepster", font_size=82, primary_color="#EDEDED", highlight_color="#FF1A1A",
                         outline_color="#3A0000", outline_width=3, shadow_color="#8B0000", shadow_depth=4,
                         shadow_opacity=90, glow_color="#B00000", glow_strength=14,
                         line_effects=["Glow", "Fade"], fade_ms=200, entrance="Blur In", exit="Blur Out",
                         anim_ms=300, word_effect="Shake", shake_strength=5, color_active_word=True,
                         max_words_per_line=3),
    "Elegant Script": dict(font="Lobster", font_size=90, primary_color="#FFF8E7", highlight_color="#F2C46D",
                           outline_color="#2B1D0E", outline_width=2, shadow_depth=3, shadow_opacity=70,
                           line_effects=["Fade", "Soft Edges"], fade_ms=300, entrance="Wipe from Center",
                           anim_ms=500, word_effect="Fade-in Words", max_words_per_line=5, max_chars_per_line=30),
    "Lower Third": dict(font="Roboto", font_size=46, primary_color="#FFFFFF", border_style="Box behind line",
                        outline_color="#0B1F3A", outline_opacity=85, outline_width=14, shadow_depth=0,
                        alignment="Bottom Left", margin_h=90, margin_v=90, max_words_per_line=8,
                        max_chars_per_line=44, entrance="Slide from Left", exit="Wipe Out", anim_ms=260),
    "Hacker Terminal": dict(font="VT323", font_size=96, primary_color="#39FF14", outline_color="#002B00",
                            outline_width=3, shadow_depth=0, glow_color="#39FF14", glow_strength=8,
                            line_effects=["Glow"], word_effect="Typewriter", alignment="Bottom Left",
                            margin_h=80, max_words_per_line=6, max_chars_per_line=32, exit="Fold Out"),
    "Sunset Karaoke": dict(font="Lilita One", font_size=80, primary_color="#FFFFFF", highlight_color="#FF7A00",
                           outline_color="#4A1A6B", outline_width=6, shadow_color="#4A1A6B", shadow_depth=3,
                           word_effect="Karaoke", karaoke_mode="Smooth Fill", entrance="Zoom Down",
                           exit="Shrink Out", anim_ms=260, max_words_per_line=4, max_chars_per_line=24),
    "Sticker Bubble": dict(font="Luckiest Guy", font_size=82, primary_color="#FFFFFF", highlight_color="#FFE14D",
                           outline_color="#FF4FA3", outline_width=10, shadow_depth=5, shadow_opacity=70,
                           alignment="Middle Center", max_words_per_line=3, max_chars_per_line=18,
                           entrance="Pop In", exit="Shrink Out", anim_ms=220, word_effect="Pop", word_scale=120,
                           color_active_word=True),
    "Desi Spotlight": dict(font="Yatra One", font_size=78, primary_color="#FFFFFF", highlight_color="#FF9933",
                           outline_color="#1A1A1A", outline_width=5, shadow_depth=2, word_effect="Spotlight",
                           spotlight_dim=40, color_active_word=True, entrance="Pop In", anim_ms=220,
                           max_words_per_line=4, max_chars_per_line=24),
    "Hindi Karaoke": dict(font="Rozha One", font_size=76, primary_color="#FFFFFF", highlight_color="#FFD700",
                          outline_color="#7A0019", outline_width=5, shadow_depth=2, word_effect="Karaoke",
                          karaoke_mode="Smooth Fill", line_effects=["Fade"], entrance="Unfold", anim_ms=240,
                          max_words_per_line=4, max_chars_per_line=26),
    # ---- Third set: popular creator caption styles
    "Bold Creator": dict(font="Montserrat Black", font_size=84, uppercase=True, primary_color="#FFFFFF",
                         highlight_color="#FFE600", outline_width=7, shadow_depth=3, shadow_opacity=70,
                         alignment="Middle Center", max_words_per_line=3, max_chars_per_line=18,
                         word_effect="Pop", word_scale=115, color_active_word=True, entrance="Pop In",
                         anim_ms=160),
    "Clean Creator": dict(font="Inter", font_size=62, primary_color="#FFFFFF", highlight_color="#7CFFB2",
                          outline_width=0, shadow_depth=4, shadow_opacity=65, alignment="Bottom Center",
                          margin_v=230, max_words_per_line=5, max_chars_per_line=28,
                          word_effect="Highlight Color", line_effects=["Fade"], fade_ms=120),
    "Story Box": dict(font="Montserrat ExtraBold", font_size=60, primary_color="#111111",
                      border_style="Box behind line", outline_color="#FFFFFF", outline_width=12, shadow_depth=0,
                      alignment="Middle Center", max_words_per_line=4, max_chars_per_line=24,
                      entrance="Pop In", exit="Shrink Out", anim_ms=180),
    "Movie Trailer": dict(font="Bebas Neue", font_size=104, uppercase=True, letter_spacing=6,
                          primary_color="#FFFFFF", outline_width=0, shadow_depth=4, shadow_opacity=85,
                          alignment="Middle Center", max_words_per_line=3, max_chars_per_line=18,
                          entrance="Tracking In", exit="Blur Out", anim_ms=450, line_effects=["Fade"],
                          fade_ms=250),
    "Impact Slam": dict(font="Anton", font_size=100, uppercase=True, primary_color="#FFFFFF",
                        highlight_color="#FF1E1E", outline_width=6, shadow_depth=4, shadow_opacity=80,
                        alignment="Middle Center", max_words_per_line=2, max_chars_per_line=14,
                        word_effect="Slam", color_active_word=True, exit="Zoom Out", anim_ms=200),
    "Marker Vlog": dict(font="Permanent Marker", font_size=88, primary_color="#FFFFFF", highlight_color="#FFD60A",
                        outline_width=5, shadow_depth=3, max_words_per_line=3, max_chars_per_line=20,
                        word_effect="Pop", word_scale=112, color_active_word=True, entrance="Swing In",
                        anim_ms=280),
    "8-bit Gamer": dict(font="Press Start 2P", font_size=46, uppercase=True, primary_color="#FFFFFF",
                        outline_width=4, shadow_depth=4, shadow_opacity=100, word_effect="Box Highlight",
                        box_color="#6C2BD9", box_padding=10, color_active_word=False, entrance="Wipe In",
                        anim_ms=250, max_words_per_line=4, max_chars_per_line=24),
    "Lifestyle Script": dict(font="Pacifico", font_size=100, primary_color="#FFFFFF", highlight_color="#FFB3D9",
                             outline_color="#E75480", outline_width=4, shadow_depth=2, shadow_opacity=40,
                             word_effect="Fade-in Words", entrance="Slide Up", anim_ms=300,
                             line_effects=["Soft Edges"], max_words_per_line=4, max_chars_per_line=26),
    "Hindi News": dict(font="Teko", font_size=74, primary_color="#FFFFFF", border_style="Box behind line",
                       outline_color="#C8102E", outline_width=12, shadow_depth=0, alignment="Bottom Left",
                       margin_h=70, margin_v=80, max_words_per_line=7, max_chars_per_line=40,
                       entrance="Slide from Left", exit="Wipe Out", anim_ms=240),
    "Hindi Reels": dict(font="Baloo 2", font_size=84, primary_color="#FFFFFF", highlight_color="#FFD60A",
                        outline_width=6, shadow_depth=3, alignment="Middle Center", max_words_per_line=3,
                        max_chars_per_line=20, word_effect="Pop", word_scale=118, color_active_word=True,
                        entrance="Pop In", anim_ms=180),
}


def _read_user_presets(path: Path) -> dict[str, dict]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def list_presets(path: Path | None = None) -> list[str]:
    path = path or config.USER_PRESETS_PATH
    user = [f"★ {name}" for name in sorted(_read_user_presets(path))]
    return list(BUILTIN_PRESETS) + user


def get_preset(name: str, path: Path | None = None) -> StyleOptions:
    path = path or config.USER_PRESETS_PATH
    if name.startswith("★ "):
        data = _read_user_presets(path).get(name[2:])
    else:
        data = BUILTIN_PRESETS.get(name)
    if data is None:
        raise KeyError(f"Unknown preset: {name}")
    return StyleOptions.from_dict(data)


def save_user_preset(name: str, style: StyleOptions, path: Path | None = None) -> str:
    path = path or config.USER_PRESETS_PATH
    name = name.strip()
    if not name:
        raise ValueError("Preset name cannot be empty")
    presets = _read_user_presets(path)
    presets[name] = style.to_dict()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(presets, indent=2, ensure_ascii=False), encoding="utf-8")
    return f"★ {name}"


def delete_user_preset(name: str, path: Path | None = None) -> None:
    path = path or config.USER_PRESETS_PATH
    if not name.startswith("★ "):
        raise ValueError("Built-in presets cannot be deleted")
    presets = _read_user_presets(path)
    presets.pop(name[2:], None)
    path.write_text(json.dumps(presets, indent=2, ensure_ascii=False), encoding="utf-8")


def reset_user_presets(path: Path | None = None) -> int:
    """Erase every custom preset. Returns how many were removed."""
    path = path or config.USER_PRESETS_PATH
    count = len(_read_user_presets(path))
    path.unlink(missing_ok=True)
    return count


# ---- Export / import (share custom presets between machines) ----
EXPORT_FORMAT = "subforge-presets"
EXPORT_VERSION = 1
MAX_IMPORT_BYTES = 1_000_000
MAX_PRESET_NAME = 60
_CHOICE_FIELDS = {
    "output_script": OUTPUT_SCRIPTS, "border_style": BORDER_STYLES, "alignment": list(ALIGNMENTS),
    "entrance": ENTRANCES, "exit": EXITS, "word_effect": WORD_EFFECTS, "karaoke_mode": list(KARAOKE_MODES),
    "video_quality": list(VIDEO_QUALITIES),
}
_COLOR_FIELDS = ("primary_color", "highlight_color", "outline_color", "shadow_color", "glow_color", "box_color")


def export_user_presets(names: list[str] | None = None, path: Path | None = None) -> dict:
    """Custom presets as a portable document. `names` may use the '★ ' labels; None exports all."""
    path = path or config.USER_PRESETS_PATH
    presets = _read_user_presets(path)
    if names is not None:
        wanted = [n[2:] if n.startswith("★ ") else n for n in names]
        missing = [n for n in wanted if n not in presets]
        if missing:
            raise ValueError(f"Not a custom preset: {', '.join(missing)}")
        presets = {n: presets[n] for n in wanted}
    if not presets:
        raise ValueError("There are no custom presets to export")
    return {
        "format": EXPORT_FORMAT, "version": EXPORT_VERSION, "app": config.APP_NAME,
        "presets": {name: StyleOptions.from_dict(data).to_dict() for name, data in presets.items()},
    }


def _sanitize(data: dict, notes: list[str], name: str) -> StyleOptions:
    """Build a StyleOptions from untrusted data, replacing anything this instance can't use with defaults."""
    from . import colors, fonts  # local import: fonts depends on ass, which depends on this module

    if not isinstance(data, dict):
        raise ValueError("not a preset")
    defaults = StyleOptions()
    clean = dict(data)
    for key, choices in _CHOICE_FIELDS.items():
        if key in clean and clean[key] not in choices:
            notes.append(f"'{name}': unknown {key.replace('_', ' ')} '{clean[key]}', using '{getattr(defaults, key)}'")
            clean.pop(key)
    for key in _COLOR_FIELDS:
        if key in clean:
            try:
                colors.parse_color(str(clean[key]))
            except ValueError:
                clean.pop(key)
    style = StyleOptions.from_dict(clean)
    style.line_effects = [e for e in style.line_effects if e in LINE_EFFECTS]
    if style.font not in fonts.load_fonts():
        notes.append(f"'{name}': font '{style.font}' isn't installed here, using '{defaults.font}'")
        style.font = defaults.font
    return style


def import_user_presets(raw: str | bytes, path: Path | None = None) -> tuple[list[str], list[str]]:
    """Import presets from an exported file (or a plain user_presets.json).

    Returns (labels of imported presets, notes for the user). A preset whose name already exists with different
    settings is imported under a new name; identical ones are skipped.
    """
    path = path or config.USER_PRESETS_PATH
    if len(raw) > MAX_IMPORT_BYTES:
        raise ValueError("File is too large to be a preset file")
    try:
        doc = json.loads(raw)
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise ValueError("This is not a valid JSON preset file")
    if not isinstance(doc, dict):
        raise ValueError("This is not a preset file")
    if "presets" in doc:
        if doc.get("format") not in (None, EXPORT_FORMAT):
            raise ValueError("This is not a preset file")
        if int(doc.get("version", 1)) > EXPORT_VERSION:
            raise ValueError("This preset file was made by a newer version of the app")
        incoming = doc["presets"]
    else:
        incoming = doc  # plain user_presets.json
    if not isinstance(incoming, dict) or not incoming:
        raise ValueError("The file contains no presets")

    existing = _read_user_presets(path)
    imported, notes = [], []
    for raw_name, data in incoming.items():
        name = " ".join(str(raw_name).split())[:MAX_PRESET_NAME]
        if not name:
            notes.append("Skipped a preset with no name")
            continue
        try:
            style = _sanitize(data, notes, name).to_dict()
        except (ValueError, TypeError):
            notes.append(f"Skipped '{name}': its settings couldn't be read")
            continue
        same = [n for n in existing if (n == name or n.startswith(f"{name} (imported"))
                and StyleOptions.from_dict(existing[n]).to_dict() == style]
        if same:
            notes.append(f"'{name}' is already here as '{same[0]}'")
            continue
        final, n = name, 1
        while final in existing:
            final = f"{name} (imported{'' if n == 1 else f' {n}'})"
            n += 1
        if final != name:
            notes.append(f"'{name}' already exists with different settings, imported as '{final}'")
        existing[final] = style
        imported.append(f"★ {final}")
    if imported:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(existing, indent=2, ensure_ascii=False), encoding="utf-8")
    return imported, notes
