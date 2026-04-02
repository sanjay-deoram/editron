"""
In-memory job store.

Every background task gets a UUID job_id. Clients poll GET /jobs/{job_id}
to check status. We use an asyncio.Lock so concurrent route handlers can
safely read/write the dict without racing.
"""

import asyncio
import uuid
from typing import Optional

from app.models.schemas import JobResponse, JobStatus

_store: dict[str, JobResponse] = {}
_lock = asyncio.Lock()


def new_job_id() -> str:
    return str(uuid.uuid4())


async def create(job_id: str) -> JobResponse:
    job = JobResponse(job_id=job_id, status=JobStatus.PENDING)
    async with _lock:
        _store[job_id] = job
    return job


async def get(job_id: str) -> Optional[JobResponse]:
    async with _lock:
        return _store.get(job_id)


async def update(job: JobResponse) -> None:
    async with _lock:
        _store[job.job_id] = job
