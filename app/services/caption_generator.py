"""
SRT caption file generator.

SRT (SubRip Text) is the simplest subtitle format — a plain text file that
FFmpeg can read and burn into video frames. Each block looks like:

  1
  00:00:00,000 --> 00:00:02,400
  Hello world this is

  2
  00:00:02,400 --> 00:00:04,100
  a test caption

We build these from Whisper's word-level timestamps. Words are grouped into
chunks of `words_per_caption` (default 5) to keep captions readable.

Key detail — timestamp offset:
  Whisper timestamps are relative to the *original* video. When we cut a clip
  starting at, say, 65.0s, we subtract `clip_start` from every timestamp so
  the SRT starts at 00:00:00 instead of 00:01:05.
"""

from pathlib import Path

from app.models.schemas import WordTimestamp


def words_in_range(
    words: list[WordTimestamp],
    clip_start: float,
    clip_end: float,
) -> list[WordTimestamp]:
    """Filter words that fall within [clip_start, clip_end)."""
    return [w for w in words if clip_start <= w.start < clip_end]


def generate_srt(
    words: list[WordTimestamp],
    clip_start: float,
    output_path: Path,
    words_per_caption: int = 8,
) -> None:
    """
    Write an SRT file from a list of WordTimestamps.

    Args:
        words: word-level timestamps (from Whisper, original video time)
        clip_start: start time of the clip in the original video (seconds)
        output_path: where to write the .srt file
        words_per_caption: how many words per subtitle block
    """
    chunks = [
        words[i : i + words_per_caption]
        for i in range(0, len(words), words_per_caption)
    ]

    blocks: list[str] = []
    for idx, chunk in enumerate(chunks, start=1):
        start_sec = chunk[0].start - clip_start
        end_sec = chunk[-1].end - clip_start
        # Force all words to lowercase for the requested aesthetic
        text = " ".join(w.word.strip().lower() for w in chunk)
        blocks.append(
            f"{idx}\n{_fmt_timestamp(start_sec)} --> {_fmt_timestamp(end_sec)}\n{text}\n"
        )

    output_path.write_text("\n".join(blocks), encoding="utf-8")


def _fmt_timestamp(seconds: float) -> str:
    """Convert seconds to SRT timestamp: HH:MM:SS,mmm"""
    seconds = max(0.0, seconds)
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds % 1) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
