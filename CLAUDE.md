# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Activate venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run the dev server
uvicorn main:app --reload

# Run all tests
pytest

# Run a single test file
pytest tests/services/test_audio_processor.py -v

# Run a single test
pytest tests/services/test_audio_processor.py::test_compute_keep_segments_inverts_silence -v
```

**System requirement:** FFmpeg must be installed (`brew install ffmpeg`).

## Architecture

Single-file entry point (`main.py`) mounts three routers. All processing is async — routes return a `job_id` immediately and run the heavy work in `BackgroundTasks` via `asyncio.to_thread` (since FFmpeg and Whisper are blocking).

```
POST /videos/remove-pauses    →  pause_removal.py  →  audio_processor + video_editor
POST /videos/generate-shorts  →  shorts.py         →  transcription + key_moment_detector + caption_generator + video_editor
GET  /jobs/{job_id}           →  jobs.py           →  store
```

**Job state** lives in `app/jobs/store.py` — an in-memory dict protected by `asyncio.Lock`. Not persistent across restarts.

**Service responsibilities:**
- `audio_processor` — runs FFmpeg `silencedetect`, parses stdout, inverts silence into keep-segments
- `transcription` — lazy-loads a `faster-whisper` model; returns word-level timestamps
- `key_moment_detector` — formats transcript with timestamps, calls Gemini 1.5 Flash (free tier), parses JSON response into `KeyMoment` list
- `caption_generator` — converts Whisper word timestamps into SRT files; offsets times relative to clip start
- `video_editor` — all FFmpeg cut/concat/subtitle-burn operations

## Environment

Copy `.env.example` to `.env` and set `GEMINI_API_KEY`. Get a free key at [aistudio.google.com](https://aistudio.google.com).

```
GEMINI_API_KEY=your_key_here
WHISPER_MODEL_SIZE=base   # tiny | base | small | medium | large-v2
OUTPUT_DIR=output
```

Whisper model downloads automatically on first transcription run.

## Testing approach

- Service tests use real FFmpeg (a synthetic 10s test video is created in `conftest.py`)
- Gemini and Whisper are mocked in unit tests (no API calls or model loads)
- Route tests mock nothing at the service level — they test HTTP concerns (status codes, validation, job_id in response)
