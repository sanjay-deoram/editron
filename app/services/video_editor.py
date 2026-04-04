"""
Video editing via FFmpeg (python wrapper: ffmpeg-python).

Three operations:

1. cut_segment — extract a single time window from a video.
   Uses `-ss` / `-to` with stream copy (`-c copy`) for speed. No re-encoding
   means the cut is near-instant but may land on the nearest keyframe.

2. cut_and_concat — remove silence by cutting keep-segments and joining them.
   Strategy: for each segment write a temp file, then use FFmpeg's concat
   demuxer (a text file listing all clips) to stitch them into one output.
   We re-encode here (libx264/aac) to avoid timestamp discontinuities that
   stream-copy concatenation can produce.

3. burn_captions — overlay an SRT file as hardcoded subtitles.
   FFmpeg's `subtitles` filter reads the SRT and renders text onto the frames.
   "Hardcoded" means the text is baked into the pixels — always visible,
   no separate subtitle track. Good for social media where players often
   mute or hide external subtitle tracks.
"""

import subprocess
import tempfile
from pathlib import Path

from app.models.schemas import Segment


def cut_segment(
    video_path: Path,
    start: float,
    end: float,
    output_path: Path,
) -> None:
    """Extract [start, end] seconds from video_path into output_path."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-ss",
        str(start),
        "-to",
        str(end),
        "-i",
        str(video_path),
        "-c",
        "copy",
        str(output_path),
    ]
    _run(cmd)


def cut_and_concat(
    video_path: Path,
    segments: list[Segment],
    output_path: Path,
) -> None:
    """
    Cut `segments` from `video_path` and concatenate into `output_path`.

    Uses a temporary directory for the intermediate per-segment clips.
    The concat demuxer reads a text file where each line is:
      file '/absolute/path/to/clip.mp4'
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        clip_paths: list[Path] = []

        for i, seg in enumerate(segments):
            clip = tmp_path / f"seg_{i:04d}.mp4"
            _cut_with_reencode(video_path, seg.start, seg.end, clip)
            clip_paths.append(clip)

        concat_list = tmp_path / "concat.txt"
        concat_list.write_text(
            "\n".join(f"file '{p}'" for p in clip_paths),
            encoding="utf-8",
        )

        cmd = [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_list),
            "-c",
            "copy",
            str(output_path),
        ]
        _run(cmd)


def burn_captions(
    video_path: Path,
    srt_path: Path,
    output_path: Path,
    font_size: int = 20,
) -> None:
    """
    Burn SRT subtitles into the video using FFmpeg's subtitles filter.

    The `force_style` option lets us control font size and position.
    Alignment=2 places captions at the bottom center (standard position).

    NOTE on escaping:
    - We use the absolute path for the SRT so FFmpeg always finds it.
    - Colons in the path are escaped as \\: (FFmpeg filter syntax).
    - We must quote the filename and force_style values so spaces and commas
      don't break the FFmpeg filter parser.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Use absolute path so FFmpeg finds the file regardless of CWD.
    srt_abs = str(srt_path.resolve())

    # Escape backslashes first, then forward-slash normalize, then escape colons.
    srt_escaped = srt_abs.replace("\\", "/").replace(":", "\\:")

    # Build force_style without escaping commas since we will quote the whole value.
    # Updated to match standard short-form aesthetic:
    #   - Bold sans-serif font (Arial)
    #   - Thick white text
    #   - Subtle black outline and shadow for readability
    force_style = (
        "FontName=Arial,"
        f"FontSize={font_size},"
        "Bold=1,"
        "Alignment=2,"
        "PrimaryColour=&H00FFFFFF,"
        "OutlineColour=&H00000000,"
        "BackColour=&H40000000,"  # Subtle shadow color (alpha + RGB)
        "Outline=1.5,"
        "Shadow=1"
    )

    # Using single quotes around the filename and force_style values
    # protects spaces, commas, and other special characters inside them.
    vf_arg = f"subtitles=filename='{srt_escaped}':force_style='{force_style}'"

    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(video_path),
        "-vf",
        vf_arg,
        "-c:a",
        "copy",
        str(output_path),
    ]
    _run(cmd)


def _cut_with_reencode(
    video_path: Path, start: float, end: float, output_path: Path
) -> None:
    """Cut a segment and re-encode to avoid concat timestamp issues."""
    cmd = [
        "ffmpeg",
        "-y",
        "-ss",
        str(start),
        "-to",
        str(end),
        "-i",
        str(video_path),
        "-c:v",
        "libx264",
        "-c:a",
        "aac",
        "-avoid_negative_ts",
        "make_zero",
        str(output_path),
    ]
    _run(cmd)


def _run(cmd: list[str]) -> None:
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"FFmpeg error:\n{result.stderr}")
