"""Verify libass selects every registered font from our files (not a system fallback). Prints failures."""
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from subtitler import fonts  # noqa: E402
from subtitler.ass import Canvas, Line, build_ass  # noqa: E402
from subtitler.models import Word  # noqa: E402
from subtitler.style import StyleOptions  # noqa: E402


def selected_font_file(font: fonts.FontInfo) -> str:
    sample = "Subtitle" if font.latin else "सबटाइटल"
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        style = StyleOptions(font=font.label, font_size=50, alignment="Middle Center")
        (tmp / "p.ass").write_text(build_ass([Line(0, 2000, [Word(0, 2000, sample)])], style, Canvas(560, 120),
                                             font.render_family), encoding="utf-8")
        fonts.prepare_fonts_dir(font, tmp / "fonts")
        r = subprocess.run(["ffmpeg", "-loglevel", "verbose", "-y", "-f", "lavfi", "-i", "color=s=560x120:d=1",
                            "-vf", "ass=p.ass:fontsdir=fonts:shaping=complex", "-frames:v", "1", "o.png"],
                           cwd=tmp, capture_output=True, text=True)
        picks = [l.split("->", 1)[1].strip() for l in r.stderr.splitlines() if "fontselect:" in l]
        return picks[0] if picks else "NO SELECTION LOGGED"


if __name__ == "__main__":
    bad = 0
    for font in fonts.load_fonts().values():
        pick = selected_font_file(font)
        ok = "/fonts/" in pick or pick.startswith("fonts/") or font.slug in pick
        bad += not ok
        print(f"{'OK ' if ok else 'BAD'} {font.label:24} -> {pick}")
    print(f"{bad} font(s) not selected correctly")
    sys.exit(1 if bad else 0)
