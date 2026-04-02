import pytest
from httpx import ASGITransport, AsyncClient

from main import app


@pytest.mark.asyncio
async def test_get_unknown_job_returns_404() -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/jobs/nonexistent-id")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_job_returns_job_response(monkeypatch) -> None:
    from app.jobs import store
    from app.models.schemas import JobResponse, JobStatus

    job = JobResponse(job_id="test-123", status=JobStatus.COMPLETED, result="output/test.mp4")
    store._store["test-123"] = job

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/jobs/test-123")

    assert response.status_code == 200
    data = response.json()
    assert data["job_id"] == "test-123"
    assert data["status"] == "completed"

    # cleanup
    del store._store["test-123"]
