import uuid
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.message import Message
from app.utils.logger import setup_logging

logger = setup_logging("services.message")


async def save_message(
    channel: str,
    raw_text: str,
    timestamp: datetime,
    db: AsyncSession,
    external_id: str | None = None,
    sender_name: str | None = None,
    conversation_key: str | None = None,
) -> Message | None:
    """
    Save a raw message to the DB.
    Returns None if a message with the same external_id already exists (dedup).
    """
    if external_id:
        result = await db.execute(
            select(Message).where(Message.external_id == external_id)
        )
        if result.scalar_one_or_none():
            logger.info("Duplicate message skipped (external_id=%s)", external_id)
            return None

    message = Message(
        channel=channel,
        external_id=external_id,
        raw_text=raw_text,
        timestamp=timestamp,
        processed=False,
        sender_name=sender_name,
        conversation_key=conversation_key,
    )
    db.add(message)
    await db.commit()
    await db.refresh(message)

    logger.info("Saved message %s from channel=%s", message.id, channel)
    return message


async def get_unprocessed(db: AsyncSession) -> list[Message]:
    """Return all messages not yet processed — used for startup recovery."""
    result = await db.execute(
        select(Message).where(Message.processed == False)  # noqa: E712
    )
    return list(result.scalars().all())
