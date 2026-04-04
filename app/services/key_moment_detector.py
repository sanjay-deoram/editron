"""
Key moment detection using Google Gemini.

Why Gemini?
  We send the full transcript (with timestamps) to Gemini and ask it to pick
  the most engaging 15–30 second windows. An LLM actually *reads* the content
  and understands context — it can tell the difference between a throwaway
  comment and a genuine insight, which rule-based heuristics can't.

Free tier (as of 2025):
  Gemini 1.5 Flash — 1,500 requests/day, 1M tokens/day, 15 RPM. A 1-hour
  transcript is ~10-15k tokens, well within the daily limit.

We ask Gemini to return structured JSON by setting response_mime_type, so we
never need to parse freeform prose.
"""

import json
import logging

import google.generativeai as genai

from app.core.config import settings
from app.models.schemas import KeyMoment, TranscriptSegment

logger = logging.getLogger(__name__)

_PROMPT_TEMPLATE = """\
You are a video editor specializing in short-form social media content.

Below is the transcript of a long-form video with timestamps in [HH:MM:SS] format.

Your task: identify the {num_clips} most engaging moments that would make great \
short-form clips. Each clip should be between {min_duration} and {max_duration} seconds long.

Look for moments that are:
- Self-contained (a complete thought or story)
- High-energy, surprising, emotional, or highly informative
- Engaging to someone who hasn't seen the full video

Transcript:
{transcript}

Return ONLY a JSON object in this exact format (no markdown, no explanation):
{{
  "key_moments": [
    {{
      "start": <float seconds>,
      "end": <float seconds>,
      "title": "<short clip title>",
      "reason": "<one sentence on why this moment is engaging>"
    }}
  ]
}}
"""


def format_transcript(segments: list[TranscriptSegment]) -> str:
    """Convert segments to a timestamped string for the Gemini prompt."""
    lines: list[str] = []
    for seg in segments:
        h = int(seg.start // 3600)
        m = int((seg.start % 3600) // 60)
        s = int(seg.start % 60)
        lines.append(f"[{h:02d}:{m:02d}:{s:02d}] {seg.text}")
    return "\n".join(lines)


def find_key_moments(
    segments: list[TranscriptSegment],
    num_clips: int,
    min_duration: int,
    max_duration: int,
) -> list[KeyMoment]:
    """
    Send the transcript to Gemini and return a list of KeyMoment windows.
    Returns an empty list if the API call fails or the response is malformed.
    """
    genai.configure(api_key=settings.gemini_api_key)
    model = genai.GenerativeModel(
        model_name="models/gemini-2.5-flash",
        generation_config={"response_mime_type": "application/json"},
    )

    transcript_text = format_transcript(segments)
    prompt = _PROMPT_TEMPLATE.format(
        num_clips=num_clips,
        min_duration=min_duration,
        max_duration=max_duration,
        transcript=transcript_text,
    )

    try:
        response = model.generate_content(prompt)
        data = json.loads(response.text)
        return [KeyMoment(**m) for m in data.get("key_moments", [])]
    except (json.JSONDecodeError, KeyError, TypeError) as e:
        logger.warning("Failed to parse Gemini response: %s", e)
        return []
