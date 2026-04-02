import json
from unittest.mock import MagicMock, patch

import pytest

from app.models.schemas import KeyMoment, TranscriptSegment
from app.services.key_moment_detector import find_key_moments, format_transcript


def _make_segments() -> list[TranscriptSegment]:
    return [
        TranscriptSegment(text="Welcome to the show.", start=0.0, end=3.0),
        TranscriptSegment(text="Today we talk about Python.", start=3.0, end=7.0),
        TranscriptSegment(text="The most important thing is testing.", start=7.0, end=12.0),
    ]


def test_format_transcript_produces_timestamped_text() -> None:
    segments = _make_segments()
    text = format_transcript(segments)
    assert "[00:00:00]" in text
    assert "Welcome to the show." in text
    assert "[00:00:03]" in text


def test_format_transcript_empty() -> None:
    assert format_transcript([]) == ""


@patch("app.services.key_moment_detector.genai")
def test_find_key_moments_parses_gemini_response(mock_genai) -> None:
    gemini_payload = json.dumps({
        "key_moments": [
            {
                "start": 7.0,
                "end": 12.0,
                "title": "Importance of Testing",
                "reason": "Speaker emphasizes testing strongly",
            }
        ]
    })
    mock_response = MagicMock()
    mock_response.text = gemini_payload

    mock_model = MagicMock()
    mock_model.generate_content.return_value = mock_response
    mock_genai.GenerativeModel.return_value = mock_model

    segments = _make_segments()
    moments = find_key_moments(segments, num_clips=1, min_duration=5, max_duration=30)

    assert len(moments) == 1
    assert isinstance(moments[0], KeyMoment)
    assert moments[0].start == 7.0
    assert moments[0].end == 12.0
    assert moments[0].title == "Importance of Testing"


@patch("app.services.key_moment_detector.genai")
def test_find_key_moments_returns_empty_on_bad_response(mock_genai) -> None:
    mock_response = MagicMock()
    mock_response.text = "not valid json at all"

    mock_model = MagicMock()
    mock_model.generate_content.return_value = mock_response
    mock_genai.GenerativeModel.return_value = mock_model

    moments = find_key_moments(_make_segments(), num_clips=1, min_duration=5, max_duration=30)
    assert moments == []
