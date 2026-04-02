from __future__ import annotations

from enum import Enum
from typing import Optional, Union

from pydantic import BaseModel, Field, field_validator


# ---------------------------------------------------------------------------
# Requests
# ---------------------------------------------------------------------------


class VideoFileRequest(BaseModel):
    file_path: str = Field(..., description="Absolute or relative path to the video file")

    @field_validator("file_path")
    @classmethod
    def path_must_not_be_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("file_path must not be empty")
        return v


class PauseRemovalRequest(VideoFileRequest):
    silence_threshold_db: float = Field(
        default=-40.0,
        description="Audio level in dB below which is considered silence",
    )
    min_silence_duration: float = Field(
        default=0.5,
        ge=0.1,
        description="Minimum seconds of consecutive silence to remove",
    )


class ShortsRequest(VideoFileRequest):
    num_clips: int = Field(default=5, ge=1, le=20)
    min_clip_duration: int = Field(default=15, ge=5, le=60, description="Seconds")
    max_clip_duration: int = Field(default=30, ge=10, le=120, description="Seconds")

    @field_validator("max_clip_duration")
    @classmethod
    def max_must_exceed_min(cls, v: int, info) -> int:
        if "min_clip_duration" in info.data and v <= info.data["min_clip_duration"]:
            raise ValueError("max_clip_duration must be greater than min_clip_duration")
        return v


# ---------------------------------------------------------------------------
# Internal data types (used between services)
# ---------------------------------------------------------------------------


class Segment(BaseModel):
    """A time range within a video (seconds)."""

    start: float
    end: float

    @property
    def duration(self) -> float:
        return self.end - self.start


class WordTimestamp(BaseModel):
    word: str
    start: float
    end: float


class TranscriptSegment(BaseModel):
    text: str
    start: float
    end: float
    words: list[WordTimestamp] = Field(default_factory=list)


class KeyMoment(BaseModel):
    start: float
    end: float
    title: str
    reason: str


# ---------------------------------------------------------------------------
# Job / response types
# ---------------------------------------------------------------------------


class JobStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class JobResponse(BaseModel):
    job_id: str
    status: JobStatus
    result: Optional[Union[list[str], str]] = None
    error: Optional[str] = None


class JobCreatedResponse(BaseModel):
    job_id: str
