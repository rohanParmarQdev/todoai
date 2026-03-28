import uuid
from datetime import datetime
from typing import Optional, Literal

from pydantic import BaseModel, Field


class AIExtractedTask(BaseModel):
    """
    Strict contract between engineering pipeline and AI module.
    AI team must return exactly this schema — no deviation.
    """

    title: str
    description: Optional[str] = None
    assigned_to: Optional[str] = None
    deadline: Optional[datetime] = None
    priority: Optional[Literal["LOW", "MEDIUM", "HIGH"]] = None
    confidence_score: float = Field(ge=0.0, le=1.0)


class TaskCreate(BaseModel):
    title: str
    description: Optional[str] = None
    assigned_to: Optional[str] = None
    deadline: Optional[datetime] = None
    priority: Optional[Literal["LOW", "MEDIUM", "HIGH"]] = None
    status: str = "PENDING"
    confidence_score: Optional[float] = None
    source_message_id: Optional[uuid.UUID] = None


class TaskRead(BaseModel):
    id: uuid.UUID
    title: str
    description: Optional[str]
    assigned_to: Optional[str]
    deadline: Optional[datetime]
    priority: Optional[str]
    status: str
    confidence_score: Optional[float]
    source_message_id: Optional[uuid.UUID]
    created_at: datetime

    model_config = {"from_attributes": True}


class TaskUpdate(BaseModel):
    status: Optional[Literal["PENDING", "DONE"]] = None
    priority: Optional[Literal["LOW", "MEDIUM", "HIGH"]] = None
    assigned_to: Optional[str] = None
    deadline: Optional[datetime] = None


class TaskListResponse(BaseModel):
    items: list[TaskRead]
    total: int
