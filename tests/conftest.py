"""
Shared fixtures.

test_video_path: a real 10-second synthetic video with two silence gaps baked
in via FFmpeg. Created once per test session and written to a temp directory.

  0s──────3s  speech (sine tone)
  3s──────5s  silence
  5s──────7s  speech
  7s──────8s  silence
  8s──────10s speech
"""

import subprocess
from pathlib import Path

import pytest


@pytest.fixture(scope="session")
def test_video_path(tmp_path_factory) -> Path:
    out_dir = tmp_path_factory.mktemp("videos")
    video_path = out_dir / "test_input.mp4"

    # Build a silent audio track segment then a tone segment using FFmpeg
    # amix / aconcat is simpler with a filter_complex expression.
    cmd = [
        "ffmpeg", "-y",
        # Generate a 10-second video: black frames at 24fps
        "-f", "lavfi", "-i", "color=black:size=1280x720:rate=24:duration=10",
        # Audio: tone at 3s, silence 3-5s, tone 5-7s, silence 7-8s, tone 8-10s
        "-f", "lavfi", "-i",
        (
            "aevalsrc='"
            "if(between(t,0,3),sin(2*PI*440*t),0)"
            "+if(between(t,5,7),sin(2*PI*440*t),0)"
            "+if(between(t,8,10),sin(2*PI*440*t),0)"
            "':s=44100:c=mono:d=10"
        ),
        "-c:v", "libx264", "-c:a", "aac",
        "-shortest",
        str(video_path),
    ]
    result = subprocess.run(cmd, capture_output=True)
    assert result.returncode == 0, f"FFmpeg test video generation failed:\n{result.stderr.decode()}"
    return video_path
