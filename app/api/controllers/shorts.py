import asyncio
import logging
import re
from pathlib import Path

from app.core.config import settings
from app.jobs import store
from app.models.schemas import JobResponse, JobStatus, ShortsRequest
from app.services.caption_generator import generate_srt, words_in_range
from app.services.key_moment_detector import find_key_moments
from app.services.transcription import transcribe
from app.services.video_editor import burn_captions, cut_segment

logger = logging.getLogger(__name__)


def _sanitize_filename(name: str) -> str:
    """Strip characters that are unsafe for filenames and FFmpeg filter paths."""
    # Replace spaces with underscores, then remove anything that isn't
    # alphanumeric, underscore, or hyphen.
    name = name.replace(" ", "_")
    name = re.sub(r"[^\w\-]", "", name)
    # Collapse repeated underscores (e.g. from "Dilemma:_Speed" → "Dilemma__Speed")
    name = re.sub(r"_+", "_", name)
    return name.strip("_")


async def run_shorts_generation(
    job_id: str,
    video_path: Path,
    request: ShortsRequest,
) -> None:
    job = JobResponse(job_id=job_id, status=JobStatus.PROCESSING)
    await store.update(job)

    try:
        # Step 1: Transcribe (slow — runs in thread)
        segments = await asyncio.to_thread(transcribe, video_path)

        # Step 2: Ask Gemini for key moments (network call — runs in thread)
        moments = await asyncio.to_thread(
            find_key_moments,
            segments,
            request.num_clips,
            request.min_clip_duration,
            request.max_clip_duration,
        )

        if not moments:
            job.status = JobStatus.FAILED
            job.error = "Gemini returned no key moments. Check your GEMINI_API_KEY or transcript."
            await store.update(job)
            return

        # Flatten all words for caption lookup
        all_words = [w for seg in segments for w in seg.words]

        output_paths: list[str] = []
        clips_dir = settings.shorts_dir / job_id
        clips_dir.mkdir(parents=True, exist_ok=True)

        # Step 3: Cut + caption each moment
        for i, moment in enumerate(moments):
            clip_stem = f"clip_{i:02d}_{_sanitize_filename(moment.title[:30])}"
            raw_clip = clips_dir / f"{clip_stem}_raw.mp4"
            srt_path = clips_dir / f"{clip_stem}.srt"
            final_clip = clips_dir / f"{clip_stem}.mp4"

            await asyncio.to_thread(
                cut_segment, video_path, moment.start, moment.end, raw_clip
            )

            clip_words = words_in_range(all_words, moment.start, moment.end)
            generate_srt(clip_words, clip_start=moment.start, output_path=srt_path)

            await asyncio.to_thread(burn_captions, raw_clip, srt_path, final_clip)

            # Clean up intermediate raw clip
            raw_clip.unlink(missing_ok=True)
            output_paths.append(str(final_clip))

        job.status = JobStatus.COMPLETED
        job.result = output_paths
    except Exception as exc:
        logger.exception("Shorts generation job %s failed", job_id)
        job.status = JobStatus.FAILED
        job.error = str(exc)

    await store.update(job)
