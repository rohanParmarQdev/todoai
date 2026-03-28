import uuid
from datetime import datetime

from sqlalchemy import String, Text, Float, DateTime, ForeignKey, ARRAY
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    title: Mapped[str] = mapped_column(String(1024), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # FK to the message this task was extracted from
    source_message_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("messages.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    assigned_to: Mapped[str | None] = mapped_column(String(255), nullable=True)
    deadline: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    # LOW | MEDIUM | HIGH
    priority: Mapped[str | None] = mapped_column(String(20), nullable=True)
    # PENDING | DONE
    status: Mapped[str] = mapped_column(
        String(20), default="PENDING", nullable=False, index=True
    )
    # 0.0 – 1.0 from AI extractor
    confidence_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    # Stored as float array — use pgvector in production for similarity search
    embedding_vector: Mapped[list | None] = mapped_column(
        ARRAY(Float), nullable=True
    )
    # SHA-256 of normalized title+channel for deduplication
    content_hash: Mapped[str | None] = mapped_column(
        String(64), nullable=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, nullable=False, index=True
    )
