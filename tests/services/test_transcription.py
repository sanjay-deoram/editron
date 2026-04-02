from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from app.models.schemas import TranscriptSegment, WordTimestamp
from app.services.transcription import transcribe


def _make_mock_segment(text: str, start: float, end: float, words: list) -> MagicMock:
    seg = MagicMock()
    seg.text = text
    seg.start = start
    seg.end = end
    seg.words = words
    return seg


def _make_mock_word(word: str, start: float, end: float) -> MagicMock:
    w = MagicMock()
    w.word = word
    w.start = start
    w.end = end
    return w


@patch("app.services.transcription.WhisperModel")
def test_transcribe_returns_typed_segments(mock_model_cls, tmp_path) -> None:
    fake_video = tmp_path / "video.mp4"
    fake_video.touch()

    mock_words = [_make_mock_word("Hello", 0.0, 0.5), _make_mock_word("world", 0.5, 1.0)]
    mock_segment = _make_mock_segment("Hello world", 0.0, 1.0, mock_words)

    mock_instance = MagicMock()
    mock_instance.transcribe.return_value = ([mock_segment], MagicMock())
    mock_model_cls.return_value = mock_instance

    result = transcribe(fake_video)

    assert len(result) == 1
    assert isinstance(result[0], TranscriptSegment)
    assert result[0].text == "Hello world"
    assert result[0].start == 0.0
    assert result[0].end == 1.0
    assert len(result[0].words) == 2
    assert isinstance(result[0].words[0], WordTimestamp)


@patch("app.services.transcription.WhisperModel")
def test_transcribe_handles_empty_audio(mock_model_cls, tmp_path) -> None:
    fake_video = tmp_path / "video.mp4"
    fake_video.touch()

    mock_instance = MagicMock()
    mock_instance.transcribe.return_value = ([], MagicMock())
    mock_model_cls.return_value = mock_instance

    result = transcribe(fake_video)
    assert result == []


@patch("app.services.transcription.WhisperModel")
def test_transcribe_passes_word_timestamps(mock_model_cls, tmp_path) -> None:
    fake_video = tmp_path / "video.mp4"
    fake_video.touch()

    mock_instance = MagicMock()
    mock_instance.transcribe.return_value = ([], MagicMock())
    mock_model_cls.return_value = mock_instance

    transcribe(fake_video)

    call_kwargs = mock_instance.transcribe.call_args
    assert call_kwargs.kwargs.get("word_timestamps") is True
