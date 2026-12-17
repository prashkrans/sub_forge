import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from subtitler import config  # noqa: E402
from subtitler.models import Word  # noqa: E402

requires_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")


@pytest.fixture(autouse=True)
def isolated_dirs(tmp_path, monkeypatch):
    """Never write into the real resources/ folder from tests."""
    monkeypatch.setattr(config, "JOBS_DIR", tmp_path / "jobs")
    monkeypatch.setattr(config, "USER_PRESETS_PATH", tmp_path / "presets.json")
    monkeypatch.setattr(config, "PRESET_PREVIEWS_DIR", tmp_path / "preset_previews")
    return tmp_path


@pytest.fixture
def words():
    return [
        Word(0, 400, "Hello"), Word(450, 900, "everyone."), Word(1000, 1300, "Today"), Word(1350, 1500, "we"),
        Word(1550, 1800, "are"), Word(1850, 2400, "testing"), Word(4000, 4500, "subtitles"),
    ]


def make_video(path: Path, size: str = "640x360", seconds: float = 3, audio: bool = True) -> Path:
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"color=c=black:s={size}:r=25:d={seconds}"]
    if audio:
        cmd += ["-f", "lavfi", "-i", f"sine=frequency=440:duration={seconds}", "-c:a", "aac", "-shortest"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)]
    subprocess.run(cmd, check=True)
    return path


@pytest.fixture
def landscape_video(tmp_path):
    return make_video(tmp_path / "clip: one, two's #1 🍋.mp4")  # hostile file name on purpose


@pytest.fixture
def portrait_video(tmp_path):
    return make_video(tmp_path / "portrait.mp4", size="360x640")
