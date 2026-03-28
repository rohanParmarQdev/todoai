import json
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Header, HTTPException, Request

from app.database import AsyncSessionLocal
from app.schemas.webhook import SlackPayload
from app.services import message_service, pipeline_service, slack_service
from app.utils.logger import setup_logging

logger = setup_logging("routes.webhooks")

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


@router.post("/slack")
async def slack_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    x_slack_signature: Optional[str] = Header(None),
    x_slack_request_timestamp: Optional[str] = Header(None),
):
    """
    Receives Slack Event API payloads.
    - Verifies signature before doing anything.
    - Returns 200 immediately (Slack requires < 3s response).
    - Stores + processes message in background.
    """
    body = await request.body()
    payload_data = json.loads(body)

    # ── URL verification challenge (one-time setup, before sig check) ─────────
    if payload_data.get("type") == "url_verification":
        logger.info("Slack URL verification challenge received")
        return {"challenge": payload_data.get("challenge")}

    # ── Signature verification ────────────────────────────────────────────────
    if not slack_service.verify_signature(
        body, x_slack_request_timestamp, x_slack_signature
    ):
        logger.warning("Slack webhook: invalid signature rejected")
        raise HTTPException(status_code=401, detail="Invalid Slack signature")

    payload = SlackPayload.model_validate(payload_data)

    # ── Message events ────────────────────────────────────────────────────────
    if payload.type == "event_callback" and payload.event:
        event = payload.event
        if event.type == "message":
            text = slack_service.extract_message_text(event.model_dump())
            if text and event.ts:
                channel_id = event.channel or ""
                is_dm = channel_id.startswith("D") or event.channel_type == "im"
                if is_dm:
                    conversation_key = f"dm_{channel_id}"
                elif event.thread_ts:
                    conversation_key = f"thread_{event.thread_ts}"
                else:
                    conversation_key = f"msg_{event.ts}"

                # Pass user_id; name resolved inside the background task so
                # the sync Slack API call never blocks this handler.
                background_tasks.add_task(
                    _store_and_process,
                    channel="slack",
                    external_id=event.ts,
                    raw_text=text,
                    user_id=event.user,
                    conversation_key=conversation_key,
                )
                logger.info("Slack message queued (ts=%s, channel=%s)", event.ts, channel_id)

    # Return immediately — Slack marks webhook as failed if we take > 3s
    return {"ok": True}


async def _store_and_process(
    channel: str,
    external_id: str,
    raw_text: str,
    user_id: str | None = None,
    conversation_key: str | None = None,
) -> None:
    """Background task: resolve sender name, save message, run pipeline."""
    # Resolve display name here — sync Slack API call is safe in a background task
    # (not blocking the webhook handler that must respond to Slack within 3s).
    sender_name = slack_service.get_user_name(user_id) if user_id else "Unknown"

    async with AsyncSessionLocal() as db:
        message = await message_service.save_message(
            channel=channel,
            raw_text=raw_text,
            timestamp=datetime.now(timezone.utc),
            db=db,
            external_id=external_id,
            sender_name=sender_name,
            conversation_key=conversation_key,
        )
        if message:
            await pipeline_service.process_message(message.id, db)
