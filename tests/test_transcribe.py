import shutil
import subprocess

import pytest

from subtitler import config, transcribe
from subtitler.models import Word


def test_result_to_segments_strips_and_converts_to_ms():
    result = {"segments": [
        {"words": [{"word": " Hello", "start": 0.0, "end": 0.42}, {"word": " ", "start": 0.4, "end": 0.4},
                   {"word": " world.", "start": 0.5, "end": 0.5}]},
        {"words": []},
    ]}
    assert transcribe.result_to_segments(result) == [[Word(0, 420, "Hello"), Word(500, 501, "world.")]]


def test_turbo_is_swapped_for_translation():
    assert transcribe.resolve_model("turbo", translate=True) == config.TRANSLATION_MODEL
    assert transcribe.resolve_model("turbo", translate=False) == "turbo"
    assert transcribe.resolve_model("small", translate=True) == "small"


@pytest.mark.slow
@pytest.mark.skipif(shutil.which("say") is None, reason="needs macOS `say` to synthesise speech")
def test_end_to_end_with_tiny_model(tmp_path):
    from subtitler import pipeline
    from subtitler.models import transcript_to_text
    from subtitler.style import StyleOptions
    audio, video = tmp_path / "s.aiff", tmp_path / "s.mp4"
    subprocess.run(["say", "-o", str(audio), "Hello world. This is a subtitle test."], check=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "color=c=black:s=640x360:r=25",
                    "-i", str(audio), "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
                    str(video)], check=True)
    segments, lang = transcribe.transcribe(str(video), "tiny", "English")
    text = transcript_to_text(segments).lower()
    assert lang == "en" and "subtitle" in text
    job = pipeline.set_segments(pipeline.new_job(str(video)), segments, lang)
    paths = pipeline.render_final(job, transcript_to_text(segments), StyleOptions(word_effect="Karaoke"))
    assert "subtitle" in open(paths["srt"], encoding="utf-8").read().lower()
