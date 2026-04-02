import asyncio
import logging
from pathlib import Path

from app.core.config import settings
from app.jobs import store
from app.models.schemas import JobResponse, JobStatus, PauseRemovalRequest
from app.services.audio_processor import compute_keep_segments, detect_silence, get_video_duration
from app.services.video_editor import cut_and_concat

logger = logging.getLogger(__name__)


async def run_pause_removal(
    job_id: str,
    video_path: Path,
    request: PauseRemovalRequest,
) -> None:
    job = JobResponse(job_id=job_id, status=JobStatus.PROCESSING)
    await store.update(job)

    try:
        # Run blocking FFmpeg calls in a thread so we don't block the event loop
        silences, duration = await asyncio.gather(
            asyncio.to_thread(
                detect_silence,
                video_path,
                request.silence_threshold_db,
                request.min_silence_duration,
            ),
            asyncio.to_thread(get_video_duration, video_path),
        )

        segments = compute_keep_segments(duration, silences)

        output_path = settings.pause_removed_dir / f"{job_id}_{video_path.stem}_no_pauses.mp4"
        output_path.parent.mkdir(parents=True, exist_ok=True)

        await asyncio.to_thread(cut_and_concat, video_path, segments, output_path)

        job.status = JobStatus.COMPLETED
        job.result = str(output_path)
    except Exception as exc:
        logger.exception("Pause removal job %s failed", job_id)
        job.status = JobStatus.FAILED
        job.error = str(exc)

    await store.update(job)
