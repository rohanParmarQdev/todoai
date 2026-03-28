"""
Verbal flow: POST /upload-audio
  1. Receive audio file
  2. Save to uploads/
  3. Transcribe via Whisper
  4. Save transcript as message (channel="verbal")
  5. Trigger same AI pipeline

Reuses the exact same pipeline as Slack and Gmail.
No special logic needed — verbal is just another channel.
"""

import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, File, HTTPException, UploadFile

from app.config import settings
from app.database import AsyncSessionLocal
from app.services import message_service, pipeline_service, transcription_service
from app.utils.logger import setup_logging

logger = setup_logging("routes.audio")

router = APIRouter(prefix="/audio", tags=["audio"])

UPLOAD_DIR = Path(settings.UPLOAD_DIR)
UPLOAD_DIR.mkdir(exist_ok=True)

MAX_BYTES = settings.MAX_AUDIO_SIZE_MB * 1024 * 1024
ALLOWED_SUFFIXES = {".mp3", ".mp4", ".mpeg", ".mpga", ".m4a", ".wav", ".webm"}


@router.post("/upload-audio")
async def upload_audio(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
):
    """
    Upload an audio file for transcription and task extraction.

    - Saves file to uploads/
    - Transcribes using Whisper (OpenAI API or mock if no API key)
    - Feeds transcript into the same AI pipeline as Slack/Gmail
    """
    # ── Validate ──────────────────────────────────────────────────────────────
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{suffix}'. Allowed: {sorted(ALLOWED_SUFFIXES)}",
        )

    content = await file.read()
    if len(content) > MAX_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Max size: {settings.MAX_AUDIO_SIZE_MB} MB",
        )

    # ── Save file ─────────────────────────────────────────────────────────────
    file_id = uuid.uuid4().hex
    save_path = UPLOAD_DIR / f"{file_id}{suffix}"
    save_path.write_bytes(content)
    logger.info("Audio saved: %s (%d bytes)", save_path.name, len(content))

    # ── Transcribe + pipeline (background) ───────────────────────────────────
    background_tasks.add_task(_transcribe_and_process, save_path)

    return {
        "status": "accepted",
        "file_id": file_id,
        "filename": file.filename,
        "size_bytes": len(content),
        "note": "Transcription and task extraction running in background",
    }


async def _transcribe_and_process(audio_path: Path) -> None:
    """Background task: transcribe → save as message → run pipeline."""
    try:
        transcript = await transcription_service.transcribe(audio_path)
    except Exception as e:
        logger.error("Transcription failed for %s: %s", audio_path.name, e)
        return

    if not transcript.strip():
        logger.warning("Empty transcript for %s — skipping pipeline", audio_path.name)
        return

    logger.info(
        "Transcript (%d chars): %.120s...", len(transcript), transcript
    )

    async with AsyncSessionLocal() as db:
        message = await message_service.save_message(
            channel="verbal",
            raw_text=transcript,
            timestamp=datetime.now(timezone.utc),
            db=db,
            external_id=audio_path.stem,  # file_id as external_id for dedup
        )
        if message:
            await pipeline_service.process_message(message.id, db)
