"""
POST /videos/generate-shorts

Accepts a path to a long-form video and kicks off a background job that:
  1. Transcribes the full video with faster-whisper (word-level timestamps)
  2. Sends the transcript to Gemini to identify the top N key moments
  3. For each moment: cuts the clip, generates an SRT, burns the captions in
  4. Saves all clips to output/shorts/

Returns a job_id immediately. Poll GET /jobs/{job_id} for status/result list.
"""

from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, HTTPException

from app.api.controllers.shorts import run_shorts_generation
from app.jobs import store
from app.models.schemas import JobCreatedResponse, ShortsRequest

router = APIRouter(prefix="/videos", tags=["videos"])


@router.post("/generate-shorts", response_model=JobCreatedResponse, status_code=202)
async def generate_shorts(
    request: ShortsRequest,
    background_tasks: BackgroundTasks,
) -> JobCreatedResponse:
    video_path = Path(request.file_path)
    if not video_path.exists():
        raise HTTPException(status_code=404, detail=f"File not found: {request.file_path}")

    job_id = store.new_job_id()
    await store.create(job_id)
    background_tasks.add_task(run_shorts_generation, job_id, video_path, request)
    return JobCreatedResponse(job_id=job_id)
