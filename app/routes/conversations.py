from collections import defaultdict
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models.message import Message

router = APIRouter(prefix="/conversations", tags=["conversations"])

_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def _ts(msg: Message) -> datetime:
    """Return a timezone-aware datetime for sorting; fall back to epoch."""
    dt = msg.timestamp
    if dt is None:
        return _EPOCH
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


@router.get("")
async def list_conversations(
    channel: str | None = None,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
):
    """
    Return messages grouped into conversations, newest conversation first.

    The `limit` applies to the number of *conversations* returned, not
    individual messages — so DMs are never crowded out by public channel
    messages filling up the row budget.

    Format:
    [
      {
        "id": 1,
        "channel": "slack",
        "conversation_key": "dm_D123",
        "conversation": [
          {"sender": "Rohan", "text": "Hey, can you send the report?"},
          ...
        ]
      }
    ]
    """
    # Fetch a large batch of recent messages (no per-message limit).
    # Order newest-first so we don't miss recent DMs when there are many
    # old public-channel messages.
    query = (
        select(Message)
        .order_by(Message.timestamp.desc())
        .limit(2000)
    )
    if channel:
        query = query.where(Message.channel == channel.lower())

    result = await db.execute(query)
    messages = list(result.scalars().all())

    # Group by conversation_key; messages without a key get their own group.
    groups: dict[str, list[Message]] = defaultdict(list)
    for msg in messages:
        key = msg.conversation_key or f"solo_{msg.id}"
        groups[key].append(msg)

    conversations = []
    for key, msgs in groups.items():
        # Sort messages within the conversation chronologically (oldest first).
        msgs_sorted = sorted(msgs, key=_ts)
        last_ts = _ts(msgs_sorted[-1])
        conversations.append({
            "channel": msgs_sorted[0].channel,
            "conversation_key": key,
            "_last_ts": last_ts,
            "conversation": [
                {
                    "sender": m.sender_name or "Unknown",
                    "text": m.raw_text,
                }
                for m in msgs_sorted
            ],
        })

    # Sort conversations newest-first, apply the conversation-level limit.
    conversations.sort(key=lambda c: c["_last_ts"], reverse=True)
    conversations = conversations[:limit]

    # Add sequential IDs and strip the internal sort key.
    for idx, conv in enumerate(conversations, start=1):
        conv["id"] = idx
        del conv["_last_ts"]

    return conversations
