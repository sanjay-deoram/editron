"""
POST /videos/remove-pauses

Accepts a path to a video file, kicks off a background job that:
  1. Detects silence windows with FFmpeg silencedetect
  2. Inverts them into keep-segments
  3. Cuts and concatenates the keep-segments into a new video (no silence)

Returns a job_id immediately. Poll GET /jobs/{job_id} for status/result.
"""

from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, HTTPException

from app.api.controllers.pause_removal import run_pause_removal
from app.jobs import store
from app.models.schemas import JobCreatedResponse, PauseRemovalRequest

router = APIRouter(prefix="/videos", tags=["videos"])


@router.post("/remove-pauses", response_model=JobCreatedResponse, status_code=202)
async def remove_pauses(
    request: PauseRemovalRequest,
    background_tasks: BackgroundTasks,
) -> JobCreatedResponse:
    video_path = Path(request.file_path)
    if not video_path.exists():
        raise HTTPException(
            status_code=404, detail=f"File not found: {request.file_path}"
        )

    job_id = store.new_job_id()
    await store.create(job_id)
    background_tasks.add_task(run_pause_removal, job_id, video_path, request)
    return JobCreatedResponse(job_id=job_id)
