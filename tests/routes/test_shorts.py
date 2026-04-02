from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from main import app


@pytest.mark.asyncio
async def test_generate_shorts_returns_job_id(tmp_path: Path) -> None:
    fake_video = tmp_path / "video.mp4"
    fake_video.touch()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/videos/generate-shorts",
            json={"file_path": str(fake_video), "num_clips": 3},
        )

    assert response.status_code == 202
    assert "job_id" in response.json()


@pytest.mark.asyncio
async def test_generate_shorts_validates_missing_file() -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/videos/generate-shorts",
            json={"file_path": "/nonexistent/video.mp4"},
        )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_generate_shorts_validates_clip_duration() -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/videos/generate-shorts",
            json={
                "file_path": "/tmp/video.mp4",
                "min_clip_duration": 30,
                "max_clip_duration": 15,
            },
        )
    assert response.status_code == 422
