from pathlib import Path

import pytest

from app.models.schemas import Segment
from app.services.audio_processor import compute_keep_segments, detect_silence


def test_detect_silence_finds_gaps(test_video_path: Path) -> None:
    # The test video has silence at ~3-5s and ~7-8s
    silences = detect_silence(test_video_path, threshold_db=-30.0, min_duration=0.3)
    assert len(silences) >= 2


def test_detect_silence_returns_ordered_segments(test_video_path: Path) -> None:
    silences = detect_silence(test_video_path, threshold_db=-30.0, min_duration=0.3)
    starts = [s.start for s in silences]
    assert starts == sorted(starts)


def test_compute_keep_segments_inverts_silence() -> None:
    silences = [Segment(start=3.0, end=5.0), Segment(start=7.0, end=8.0)]
    keep = compute_keep_segments(total_duration=10.0, silence_segments=silences)
    assert len(keep) == 3
    assert keep[0] == Segment(start=0.0, end=3.0)
    assert keep[1] == Segment(start=5.0, end=7.0)
    assert keep[2] == Segment(start=8.0, end=10.0)


def test_compute_keep_segments_no_silence() -> None:
    keep = compute_keep_segments(total_duration=10.0, silence_segments=[])
    assert keep == [Segment(start=0.0, end=10.0)]


def test_compute_keep_segments_silence_at_start() -> None:
    silences = [Segment(start=0.0, end=2.0)]
    keep = compute_keep_segments(total_duration=10.0, silence_segments=silences)
    assert keep == [Segment(start=2.0, end=10.0)]


def test_compute_keep_segments_silence_at_end() -> None:
    silences = [Segment(start=8.0, end=10.0)]
    keep = compute_keep_segments(total_duration=10.0, silence_segments=silences)
    assert keep == [Segment(start=0.0, end=8.0)]
