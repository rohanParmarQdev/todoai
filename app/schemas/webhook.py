from pydantic import BaseModel, ConfigDict
from typing import Optional


class SlackEvent(BaseModel):
    model_config = ConfigDict(extra="ignore")

    type: str
    channel: Optional[str] = None
    channel_type: Optional[str] = None  # "im" for DMs, "channel" for public, etc.
    user: Optional[str] = None
    text: Optional[str] = None
    ts: Optional[str] = None        # Slack message timestamp — used as external_id
    thread_ts: Optional[str] = None # Parent thread timestamp (present if message is in a thread)
    subtype: Optional[str] = None   # bot_message, channel_join, etc.
    bot_id: Optional[str] = None


class SlackPayload(BaseModel):
    """Top-level Slack Event API payload."""
    model_config = ConfigDict(extra="ignore")

    type: str                          # url_verification | event_callback
    token: Optional[str] = None
    challenge: Optional[str] = None   # only present on url_verification
    team_id: Optional[str] = None
    event: Optional[SlackEvent] = None
    event_id: Optional[str] = None
