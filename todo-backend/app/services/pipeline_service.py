"""
Central pipeline: message → AI extraction → task dedup → task storage → embeddings.

Flow:
  1. Fetch message from DB
  2. Call AI extractor → get list of AIExtractedTask
  3. For each task: dedup check → save → generate embedding
  4. Mark message as processed

The AI extractor stub in app/ai/extractor.py returns [] until the AI team
delivers their model. Once they do, no other file needs to change.
"""

import hashlib
import uuid
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.ai.extractor import TaskExtractor
from app.models.message import Message
from app.models.task import Task
from app.schemas.task import AIExtractedTask
from app.utils.logger import setup_logging

logger = setup_logging("services.pipeline")


# ── Embedding (optional) ──────────────────────────────────────────────────────

def _generate_embedding(text: str) -> list[float] | None:
    """
    Generate a vector embedding for the task title.
    Uses sentence-transformers if installed; otherwise returns None gracefully.
    The AI team will replace this with their chosen embedding model.
    """
    try:
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer("all-MiniLM-L6-v2")
        return model.encode(text).tolist()
    except ImportError:
        return None  # embedding_vector stays null — acceptable for POC
    except Exception as e:
        logger.warning("Embedding generation failed: %s", e)
        return None


# ── Deduplication ─────────────────────────────────────────────────────────────

def _content_hash(title: str, channel: str) -> str:
    """SHA-256 hash of normalized title + channel for dedup."""
    normalized = f"{title.strip().lower()}:{channel.lower()}"
    return hashlib.sha256(normalized.encode()).hexdigest()


async def _is_duplicate(title: str, channel: str, db: AsyncSession) -> bool:
    """Return True if a task with the same title+channel already exists."""
    h = _content_hash(title, channel)
    result = await db.execute(
        select(Task).where(Task.content_hash == h).limit(1)
    )
    return result.scalar_one_or_none() is not None


# ── Task saving ───────────────────────────────────────────────────────────────

async def _save_task(
    extracted: AIExtractedTask,
    message: Message,
    db: AsyncSession,
) -> Task | None:
    """Dedup check then persist one task. Returns None if duplicate."""
    if await _is_duplicate(extracted.title, message.channel, db):
        logger.info("Duplicate task skipped: %r", extracted.title)
        return None

    embedding = _generate_embedding(extracted.title)

    task = Task(
        title=extracted.title,
        description=extracted.description,
        source_message_id=message.id,
        assigned_to=extracted.assigned_to,
        deadline=extracted.deadline,
        priority=extracted.priority,
        status="PENDING",
        confidence_score=extracted.confidence_score,
        embedding_vector=embedding,
        content_hash=_content_hash(extracted.title, message.channel),
    )
    db.add(task)
    return task


# ── Main pipeline entry point ─────────────────────────────────────────────────

async def process_message(message_id: uuid.UUID, db: AsyncSession) -> int:
    """
    Full pipeline: fetch → extract → dedup → save tasks → mark processed.

    Returns number of tasks created (0 when AI stub is active).
    """
    message = await db.get(Message, message_id)
    if not message:
        logger.error("Pipeline: message %s not found", message_id)
        return 0

    logger.info(
        "Pipeline: processing message %s [channel=%s, %d chars]",
        message_id,
        message.channel,
        len(message.raw_text),
    )

    try:
        extractor = TaskExtractor()
        extracted_tasks = await extractor.extract_tasks(message.raw_text)

        saved_count = 0
        for extracted in extracted_tasks:
            task = await _save_task(extracted, message, db)
            if task:
                saved_count += 1

        message.processed = True
        await db.commit()

        logger.info(
            "Pipeline: message %s done | tasks created=%d (extractor returned %d)",
            message_id,
            saved_count,
            len(extracted_tasks),
        )
        return saved_count

    except Exception as e:
        await db.rollback()
        logger.exception("Pipeline: failed for message %s: %s", message_id, e)
        return 0
