from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from main import app


@pytest.mark.asyncio
async def test_remove_pauses_returns_job_id(tmp_path: Path) -> None:
    fake_video = tmp_path / "video.mp4"
    fake_video.touch()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/videos/remove-pauses",
            json={"file_path": str(fake_video)},
        )

    assert response.status_code == 202
    assert "job_id" in response.json()


@pytest.mark.asyncio
async def test_remove_pauses_validates_empty_path() -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/videos/remove-pauses",
            json={"file_path": "   "},
        )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_remove_pauses_validates_missing_file() -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/videos/remove-pauses",
            json={"file_path": "/nonexistent/video.mp4"},
        )
    assert response.status_code == 404
