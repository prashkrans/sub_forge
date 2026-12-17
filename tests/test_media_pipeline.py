import subprocess

import pytest
from PIL import Image, ImageChops, ImageStat

from subtitler import media, pipeline
from subtitler.models import Word
from subtitler.style import StyleOptions
from tests.conftest import requires_ffmpeg

pytestmark = requires_ffmpeg


def _job_with_words(video, words):
    job = pipeline.new_job(str(video))
    return pipeline.set_segments(job, [words], "en")


def test_probe(landscape_video, portrait_video):
    info = media.probe(landscape_video)
    assert (info.width, info.height, info.has_audio) == (640, 360, True)
    assert info.duration == pytest.approx(3, abs=0.2)
    assert media.probe(portrait_video).height == 640


def test_safe_stem():
    assert pipeline.safe_stem("/x/clip: one, two's #1 🍋.mp4") == "clip_one_two_s_1"
    assert pipeline.safe_stem("🍋.mp4") == "video"


def test_preview_frame_contains_subtitle_text(landscape_video):
    job = _job_with_words(landscape_video, [Word(0, 1500, "HELLO"), Word(1500, 2000, "WORLD")])
    style = StyleOptions(font="Roboto", font_size=120, primary_color="#FFFFFF", alignment="Middle Center")
    frame = Image.open(pipeline.render_preview_frame(job, "HELLO WORLD", style, 1.0)).convert("L")
    assert ImageStat.Stat(frame).extrema[0][1] > 200  # white text drawn on a black video
    blank = Image.open(pipeline.render_preview_frame(job, "HELLO WORLD", style, 2.8)).convert("L")
    assert ImageStat.Stat(blank).extrema[0][1] < 30  # nothing on screen after the last line ends


def test_devanagari_uses_complex_shaping(landscape_video, tmp_path):
    """Regression: the `subtitles` filter garbled matras (दिखता rendered as दखिता)."""
    job = _job_with_words(landscape_video, [Word(0, 2500, "दिखता")])
    style = StyleOptions(font="Mukta", font_size=200, alignment="Middle Center")
    ours = pipeline.render_preview_frame(job, "दिखता", style, 1.0)
    work = tmp_path / "simple"
    pipeline.write_subtitles(job, pipeline.build_lines(job, "दिखता", style), style, work)
    simple = tmp_path / "simple.png"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", "1", "-copyts", "-i", str(landscape_video),
                    "-vf", "ass=subs.ass:fontsdir=fonts:shaping=simple", "-frames:v", "1", str(simple)],
                   cwd=work, check=True)
    diff = ImageChops.difference(Image.open(ours).convert("L"), Image.open(simple).convert("L"))
    assert diff.getbbox() is not None, "complex and simple shaping rendered identically"


def test_render_final_outputs(landscape_video):
    job = _job_with_words(landscape_video, [Word(100, 900, "One"), Word(1000, 1800, "two.")])
    paths = pipeline.render_final(job, "One two.", StyleOptions(font="Bangers", video_quality="Small file"))
    info = media.probe(paths["video"])
    assert (info.width, info.height, info.has_audio) == (640, 360, True)
    assert info.duration == pytest.approx(3, abs=0.2)
    assert "One two." in open(paths["srt"], encoding="utf-8").read()
    assert open(paths["vtt"], encoding="utf-8").read().startswith("WEBVTT")
    assert "PlayResX: 1920" in open(paths["ass"], encoding="utf-8").read()


def test_render_uses_edited_transcript(landscape_video):
    job = _job_with_words(landscape_video, [Word(100, 900, "teh"), Word(1000, 1800, "cat")])
    paths = pipeline.render_final(job, "the cat", StyleOptions(font="Roboto", video_quality="Small file"))
    srt = open(paths["srt"], encoding="utf-8").read()
    assert "the cat" in srt and "teh" not in srt


def test_preview_clip(portrait_video):
    job = _job_with_words(portrait_video, [Word(0, 2000, "Hi")])
    clip = pipeline.render_preview_clip(job, "Hi", StyleOptions(font="Roboto", word_effect="Pop"), 0.5, seconds=1)
    assert media.probe(clip).duration == pytest.approx(1, abs=0.3)


def test_default_preview_time_points_at_first_words(landscape_video):
    job = _job_with_words(landscape_video, [Word(1000, 1200, "a"), Word(1200, 1400, "b"), Word(1400, 2000, "c")])
    assert pipeline.default_preview_time(job) == 1.5


def test_cleanup_old_jobs(landscape_video):
    import os
    import time
    job = pipeline.new_job(str(landscape_video))
    old = time.time() - 72 * 3600
    os.utime(job["dir"], (old, old))
    assert pipeline.cleanup_old_jobs(48) == 1
