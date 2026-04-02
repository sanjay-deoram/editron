from pathlib import Path

import pytest

from app.models.schemas import Segment
from app.services.video_editor import burn_captions, cut_and_concat, cut_segment


def test_cut_segment_produces_output_file(test_video_path: Path, tmp_path: Path) -> None:
    output = tmp_path / "clip.mp4"
    cut_segment(test_video_path, start=0.0, end=3.0, output_path=output)
    assert output.exists()
    assert output.stat().st_size > 0


def test_cut_and_concat_removes_silence(test_video_path: Path, tmp_path: Path) -> None:
    # Keep only the first 3s and 5-7s chunks (skipping the silence gaps)
    segments = [Segment(start=0.0, end=3.0), Segment(start=5.0, end=7.0)]
    output = tmp_path / "no_silence.mp4"
    cut_and_concat(test_video_path, segments=segments, output_path=output)
    assert output.exists()
    assert output.stat().st_size > 0


def test_cut_and_concat_single_segment(test_video_path: Path, tmp_path: Path) -> None:
    segments = [Segment(start=1.0, end=4.0)]
    output = tmp_path / "single.mp4"
    cut_and_concat(test_video_path, segments=segments, output_path=output)
    assert output.exists()


def test_burn_captions_produces_output_file(test_video_path: Path, tmp_path: Path) -> None:
    srt_path = tmp_path / "test.srt"
    srt_path.write_text(
        "1\n00:00:00,000 --> 00:00:02,000\nHello world\n\n",
        encoding="utf-8",
    )
    output = tmp_path / "captioned.mp4"
    burn_captions(test_video_path, srt_path=srt_path, output_path=output)
    assert output.exists()
    assert output.stat().st_size > 0
