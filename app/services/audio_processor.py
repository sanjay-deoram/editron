"""
Audio silence detection.

Uses FFmpeg's built-in `silencedetect` filter — no extra ML model needed.

How it works:
  FFmpeg processes the audio stream and prints log lines like:
    [silencedetect] silence_start: 3.14
    [silencedetect] silence_end: 5.02 | silence_duration: 1.88
  We parse these lines to build Segment objects, then `compute_keep_segments`
  inverts them so the caller knows which time ranges to keep.
"""

import re
import subprocess
from pathlib import Path
from app.core.config import settings
from app.models.schemas import Segment


def detect_silence(
    video_path: Path,
    threshold_db: float = -40.0,
    min_duration: float = 0.5,
) -> list[Segment]:
    """Run FFmpeg silencedetect and return a list of silent Segments."""
    cmd = [
        "ffmpeg",
        "-i",
        str(video_path),
        "-threads",
        str(settings.ffmpeg_threads),
        "-af",
        f"silencedetect=noise={threshold_db}dB:d={min_duration}",
        "-f",
        "null",
        "-",
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    # FFmpeg writes filter output to stderr
    return _parse_silence_output(result.stderr)


def _parse_silence_output(stderr: str) -> list[Segment]:
    starts: list[float] = []
    ends: list[float] = []

    for line in stderr.splitlines():
        if "silence_start" in line:
            m = re.search(r"silence_start:\s*([\d.]+)", line)
            if m:
                starts.append(float(m.group(1)))
        elif "silence_end" in line:
            m = re.search(r"silence_end:\s*([\d.]+)", line)
            if m:
                ends.append(float(m.group(1)))

    # Pair starts with ends; drop any unpaired trailing start
    return [Segment(start=s, end=e) for s, e in zip(starts, ends)]


def compute_keep_segments(
    total_duration: float,
    silence_segments: list[Segment],
) -> list[Segment]:
    """
    Invert silence windows into the segments we want to keep.

    Example:
      total=10s, silence=[3-5, 7-8]  →  keep=[0-3, 5-7, 8-10]
    """
    if not silence_segments:
        return [Segment(start=0.0, end=total_duration)]

    keep: list[Segment] = []
    cursor = 0.0

    for silence in silence_segments:
        if silence.start > cursor:
            keep.append(Segment(start=cursor, end=silence.start))
        cursor = silence.end

    if cursor < total_duration:
        keep.append(Segment(start=cursor, end=total_duration))

    return keep


def get_video_duration(video_path: Path) -> float:
    """Return the duration of a video file in seconds."""
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(video_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return float(result.stdout.strip())
