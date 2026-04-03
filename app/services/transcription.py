from __future__ import annotations

"""
Audio transcription via faster-whisper.

Why faster-whisper?
  It's a re-implementation of OpenAI's Whisper model using CTranslate2 — runs
  ~4x faster with less memory than the original, and crucially gives us
  word-level timestamps. Those timestamps serve double duty: Gemini uses the
  full transcript to find key moments, and caption_generator uses per-word
  timings to build SRT subtitle files.

Model sizes (tradeoff: accuracy vs. speed):
  tiny, base, small, medium, large-v2, large-v3
  "base" is a good default — fast on CPU, accurate enough for clear speech.
"""

from pathlib import Path

from faster_whisper import WhisperModel

from app.core.config import settings
from app.models.schemas import TranscriptSegment, WordTimestamp

_model: WhisperModel | None = None


def _get_model() -> WhisperModel:
    """Lazy-load the Whisper model (downloads on first use, cached after)."""
    global _model
    if _model is None:
        _model = WhisperModel(
            settings.whisper_model_size, device="cpu", compute_type="int8"
        )
    return _model


def transcribe(video_path: Path) -> list[TranscriptSegment]:
    """
    Transcribe a video file and return typed segments with word timestamps.

    Each TranscriptSegment contains:
      - text: the spoken words in that segment
      - start / end: time in seconds
      - words: list of WordTimestamp for caption generation
    """
    model = _get_model()
    segments, _ = model.transcribe(
        str(video_path),
        word_timestamps=True,
        beam_size=5,
    )

    result: list[TranscriptSegment] = []
    for seg in segments:
        words = [
            WordTimestamp(word=w.word, start=w.start, end=w.end)
            for w in (seg.words or [])
        ]
        result.append(
            TranscriptSegment(
                text=seg.text.strip(),
                start=seg.start,
                end=seg.end,
                words=words,
            )
        )
    return result
