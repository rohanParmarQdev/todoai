import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import AsyncSessionLocal, get_db
from app.models.message import Message
from app.schemas.message import MessageRead
from app.services import pipeline_service
from app.utils.logger import setup_logging

logger = setup_logging("routes.messages")

router = APIRouter(prefix="/messages", tags=["messages"])


@router.get("", response_model=list[MessageRead])
async def list_messages(
    channel: str | None = None,
    processed: bool | None = None,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
):
    """List raw messages. Useful for audit and debugging."""
    query = select(Message).order_by(Message.timestamp.desc()).limit(limit)
    if channel:
        query = query.where(Message.channel == channel.lower())
    if processed is not None:
        query = query.where(Message.processed == processed)

    result = await db.execute(query)
    return list(result.scalars().all())


@router.get("/{message_id}", response_model=MessageRead)
async def get_message(message_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    message = await db.get(Message, message_id)
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    return message


@router.post("/{message_id}/reprocess")
async def reprocess_message(
    message_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """
    Re-run AI extraction on a stored message.

    Critical for demo: once the AI team delivers their real extractor,
    call this on all historical messages to extract tasks retroactively
    without re-fetching from Slack/Gmail.
    """
    message = await db.get(Message, message_id)
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")

    # Reset processed flag so pipeline runs again
    message.processed = False
    await db.commit()

    background_tasks.add_task(_reprocess, message_id)
    logger.info("Reprocess triggered for message %s", message_id)

    return {
        "status": "reprocess triggered",
        "message_id": str(message_id),
        "channel": message.channel,
    }


async def _reprocess(message_id: uuid.UUID) -> None:
    async with AsyncSessionLocal() as db:
        await pipeline_service.process_message(message_id, db)
