from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import jobs, pause_removal, shorts
from app.core.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure output directories exist before accepting requests
    settings.pause_removed_dir.mkdir(parents=True, exist_ok=True)
    settings.shorts_dir.mkdir(parents=True, exist_ok=True)
    yield


app = FastAPI(
    title="Editron",
    description="Long-form video processing API — pause removal and short-form clip generation.",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(pause_removal.router)
app.include_router(shorts.router)
app.include_router(jobs.router)


@app.get("/")
def health() -> dict[str, str]:
    return {"status": "ok"}
