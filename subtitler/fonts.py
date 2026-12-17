"""Font registry. fonts.json lists the curated font files; family names and script support are read from the files."""
from __future__ import annotations

import json
import logging
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from fontTools.ttLib import TTFont

from . import config

RENAMED_FONTS_DIR = config.FONT_RENDER_CACHE

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class FontInfo:
    label: str
    path: Path
    family: str
    latin: bool
    devanagari: bool

    @property
    def scripts_label(self) -> str:
        return " + ".join(s for s, ok in (("Latin", self.latin), ("देवनागरी", self.devanagari)) if ok)

    @property
    def slug(self) -> str:
        return re.sub(r"[^a-z0-9]+", "-", self.label.lower()).strip("-")

    @property
    def render_family(self) -> str:
        """Private family name written into the renamed copy used for rendering (see prepare_fonts_dir)."""
        return f"SubFont {self.slug}"


def _inspect(path: Path) -> tuple[str, bool, bool]:
    font = TTFont(str(path), fontNumber=0, lazy=True)
    cmap = font.getBestCmap() or {}
    family = font["name"].getBestFamilyName()
    latin = all(ord(c) in cmap for c in "AZaz")
    devanagari = all(cp in cmap for cp in (0x0915, 0x093E, 0x094D))  # क, ा, ्
    return family, latin, devanagari


@lru_cache(maxsize=None)
def load_fonts(json_path: Path = config.FONTS_JSON_PATH, fonts_dir: Path = config.FONTS_DIR) -> dict[str, FontInfo]:
    entries = json.loads(Path(json_path).read_text(encoding="utf-8"))["fonts"]
    fonts: dict[str, FontInfo] = {}
    for e in entries:
        path = Path(fonts_dir) / e["file"]
        if not path.exists():
            # Local-only fonts (not redistributable) are absent from fresh clones and Docker images; that's expected
            (log.warning if e.get("bundled", True) else log.debug)("Font file missing, skipping: %s", path)
            continue
        family, latin, dev = _inspect(path)
        fonts[e["label"]] = FontInfo(e["label"], path, family, latin, dev)
    return fonts


def fonts_for(needs_devanagari: bool, needs_latin: bool = True) -> list[FontInfo]:
    return [f for f in load_fonts().values()
            if (f.devanagari or not needs_devanagari) and (f.latin or not needs_latin)]


def get_font(label: str) -> FontInfo:
    fonts = load_fonts()
    if label not in fonts:
        raise KeyError(f"Unknown font: {label}")
    return fonts[label]


def _renamed_copy(font: FontInfo) -> Path:
    """A cached copy of the font whose family name is unique to this app.

    libass prefers installed system fonts with the same family name (macOS ships e.g. its own Mukta Regular), and
    some fonts are not matched by their own names at all. A private family name makes the selection deterministic.
    """
    RENAMED_FONTS_DIR.mkdir(parents=True, exist_ok=True)
    out = RENAMED_FONTS_DIR / f"{font.slug}{font.path.suffix.lower()}"
    if out.exists() and out.stat().st_mtime >= font.path.stat().st_mtime:
        return out
    tt = TTFont(str(font.path), fontNumber=0)
    name = tt["name"]
    family, ps = font.render_family, font.render_family.replace(" ", "-")
    for rec in list(name.names):
        if rec.nameID in (1, 16):
            name.setName(family, rec.nameID, rec.platformID, rec.platEncID, rec.langID)
        elif rec.nameID == 2:
            name.setName("Regular", 2, rec.platformID, rec.platEncID, rec.langID)
        elif rec.nameID in (4, 18):
            name.setName(family, rec.nameID, rec.platformID, rec.platEncID, rec.langID)
        elif rec.nameID == 6:
            name.setName(ps, 6, rec.platformID, rec.platEncID, rec.langID)
        elif rec.nameID == 17:
            name.setName("Regular", 17, rec.platformID, rec.platEncID, rec.langID)
    name.setName(family, 1, 3, 1, 0x409)  # make sure a Windows/Unicode family record exists
    if "OS/2" in tt:
        tt["OS/2"].usWeightClass = 400  # libass requests weight 400 when Bold is off; match it exactly
    if "CFF " in tt:
        cff = tt["CFF "].cff
        cff.fontNames = [ps]
        top = cff.topDictIndex[0]
        top.FamilyName, top.FullName = family, family
    tmp = out.with_suffix(out.suffix + ".tmp")
    tt.save(str(tmp))
    tmp.replace(out)
    return out


def prepare_fonts_dir(font: FontInfo, dest: Path) -> Path:
    """Fonts folder for one render, holding only the renamed copy of the chosen font."""
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    shutil.copy2(_renamed_copy(font), dest)
    return dest


# ---------------------------------------------------------------- previews

def _preview_text(font: FontInfo) -> str:
    if font.latin and font.devanagari:
        return "Subtitle Style · सबटाइटल"
    if font.devanagari:
        return "सबटाइटल स्टाइल"
    return "Subtitle Style 123"


def render_preview(font: FontInfo, out_path: Path, width: int = 560, height: int = 120) -> Path:
    from .ass import Canvas, Line, build_ass
    from .models import Word
    from .style import StyleOptions

    style = StyleOptions(font=font.label, font_size=round(height * 0.42), alignment="Middle Center",
                         outline_width=2, shadow_depth=0, primary_color="#FFFFFF", margin_h=10)
    line = Line(0, 5000, [Word(0, 5000, _preview_text(font))])
    canvas = Canvas(width=width, height=height)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "p.ass").write_text(build_ass([line], style, canvas, font.render_family), encoding="utf-8")
        prepare_fonts_dir(font, tmp / "fonts")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"color=c=0x2b2d42:s={width}x{height}:d=1",
             "-vf", "ass=p.ass:fontsdir=fonts:shaping=complex", "-frames:v", "1", str(out_path.resolve())],
            cwd=tmp, check=True,
        )
    return out_path


def preview_path(font: FontInfo) -> Path:
    return config.FONT_PREVIEWS_DIR / f"{font.slug}.png"


def ensure_previews() -> None:
    for font in load_fonts().values():
        p = preview_path(font)
        if not p.exists():
            log.info("Rendering font preview for %s", font.label)
            render_preview(font, p)
