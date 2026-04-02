from pathlib import Path

import pytest

from app.models.schemas import WordTimestamp
from app.services.caption_generator import generate_srt, words_in_range


def _words() -> list[WordTimestamp]:
    return [
        WordTimestamp(word="Hello", start=0.0, end=0.5),
        WordTimestamp(word="world", start=0.5, end=1.0),
        WordTimestamp(word="this", start=1.0, end=1.3),
        WordTimestamp(word="is", start=1.3, end=1.5),
        WordTimestamp(word="a", start=1.5, end=1.6),
        WordTimestamp(word="test", start=1.6, end=2.0),
    ]


def test_words_in_range_filters_correctly() -> None:
    filtered = words_in_range(_words(), clip_start=0.5, clip_end=1.5)
    assert all(0.5 <= w.start < 1.5 for w in filtered)


def test_words_in_range_empty_when_no_overlap() -> None:
    filtered = words_in_range(_words(), clip_start=10.0, clip_end=20.0)
    assert filtered == []


def test_generate_srt_creates_file(tmp_path: Path) -> None:
    srt_path = tmp_path / "captions.srt"
    generate_srt(_words(), clip_start=0.0, output_path=srt_path, words_per_caption=3)
    assert srt_path.exists()
    content = srt_path.read_text()
    assert "Hello world this" in content
    assert "-->" in content


def test_generate_srt_format_is_valid(tmp_path: Path) -> None:
    srt_path = tmp_path / "captions.srt"
    generate_srt(_words(), clip_start=0.0, output_path=srt_path, words_per_caption=2)
    lines = srt_path.read_text().strip().splitlines()
    # First block: index, timecode, text, blank
    assert lines[0] == "1"
    assert "-->" in lines[1]


def test_generate_srt_offsets_timestamps_to_clip_start(tmp_path: Path) -> None:
    # Words start at 10s in the original video; clip starts at 10s → SRT should start at 0s
    words = [
        WordTimestamp(word="Hey", start=10.0, end=10.5),
        WordTimestamp(word="there", start=10.5, end=11.0),
    ]
    srt_path = tmp_path / "captions.srt"
    generate_srt(words, clip_start=10.0, output_path=srt_path, words_per_caption=2)
    content = srt_path.read_text()
    assert "00:00:00,000" in content
