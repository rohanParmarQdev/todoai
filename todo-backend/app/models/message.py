import uuid
from datetime import datetime

from sqlalchemy import String, Text, Boolean, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    # Channel source: slack | gmail | verbal
    channel: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    # Original ID from the source platform (Slack message ts, Gmail message ID)
    external_id: Mapped[str | None] = mapped_column(
        String(512), nullable=True, unique=True
    )
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    # False until pipeline_service has processed it
    processed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    # Display name of the sender (resolved from Slack user ID, Gmail From header, etc.)
    sender_name: Mapped[str | None] = mapped_column(String(256), nullable=True)
    # Groups related messages into a conversation (DM channel ID, thread ts, etc.)
    conversation_key: Mapped[str | None] = mapped_column(String(512), nullable=True, index=True)
