import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class MessageRead(BaseModel):
    id: uuid.UUID
    channel: str
    external_id: Optional[str]
    raw_text: str
    timestamp: datetime
    processed: bool

    model_config = {"from_attributes": True}
