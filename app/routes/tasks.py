import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.database import get_db
from app.models.message import Message
from app.models.task import Task
from app.schemas.task import TaskRead, TaskUpdate, TaskListResponse
from app.utils.logger import setup_logging

logger = setup_logging("routes.tasks")

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("", response_model=TaskListResponse)
async def list_tasks(
    channel: Optional[str] = None,
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    """List tasks with optional filters: channel (slack/gmail/verbal), status (PENDING/DONE)."""
    query = select(Task)

    if status:
        query = query.where(Task.status == status.upper())

    if channel:
        # Join to messages to filter by source channel
        query = (
            query.join(Message, Task.source_message_id == Message.id)
            .where(Message.channel == channel.lower())
        )

    result = await db.execute(query.order_by(Task.created_at.desc()))
    tasks = result.scalars().all()

    return TaskListResponse(items=list(tasks), total=len(tasks))


@router.get("/stats", tags=["tasks"])
async def task_stats(db: AsyncSession = Depends(get_db)):
    """Aggregate counts — used by Streamlit dashboard."""
    total = await db.scalar(select(func.count(Task.id)))
    pending = await db.scalar(
        select(func.count(Task.id)).where(Task.status == "PENDING")
    )
    done = await db.scalar(
        select(func.count(Task.id)).where(Task.status == "DONE")
    )
    return {"total": total or 0, "pending": pending or 0, "done": done or 0}


@router.get("/{task_id}", response_model=TaskRead)
async def get_task(task_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    task = await db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.patch("/{task_id}", response_model=TaskRead)
async def update_task(
    task_id: uuid.UUID,
    data: TaskUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update task status, priority, assigned_to, or deadline."""
    task = await db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    for field, value in data.model_dump(exclude_none=True).items():
        setattr(task, field, value)

    await db.commit()
    await db.refresh(task)
    logger.info("Task %s updated: %s", task_id, data.model_dump(exclude_none=True))
    return task
