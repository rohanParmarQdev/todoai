"""
Fetches historical messages from Slack and stores them via the same pipeline
as live webhook events.

Two token modes:
  - Bot token  (xoxb-): public/private channels + DMs the bot participates in
  - User token (xoxp-): ALL channels and DMs the authenticated user participates in,
                        including person-to-person DMs that the bot never sees
"""

from datetime import datetime, timezone

from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.services import message_service, pipeline_service
from app.services.slack_service import get_user_name, normalize_text
from app.utils.logger import setup_logging

logger = setup_logging("services.slack_history")


def _conversation_key(channel_id: str, msg: dict) -> str:
    """Same logic as webhook handler: DM / thread / standalone."""
    if channel_id.startswith("D"):
        return f"dm_{channel_id}"
    thread_ts = msg.get("thread_ts")
    if thread_ts and thread_ts != msg.get("ts"):
        return f"thread_{thread_ts}"
    return f"msg_{msg.get('ts', '')}"


async def sync_all_channels(db: AsyncSession) -> int:
    """
    Pull history from every channel/DM the bot and (if configured) the user
    has access to.  Returns total number of new messages stored.
    """
    total = 0

    # ── Bot token: public channels + DMs involving the bot ────────────────────
    if settings.SLACK_BOT_TOKEN:
        total += await _sync_with_token(
            settings.SLACK_BOT_TOKEN,
            types="public_channel,private_channel,im,mpim",
            db=db,
            label="bot",
        )
    else:
        logger.warning("SLACK_BOT_TOKEN not set — skipping bot-token sync")

    # ── User token: person-to-person DMs and all channels the user is in ──────
    if settings.SLACK_USER_TOKEN:
        total += await _sync_with_token(
            settings.SLACK_USER_TOKEN,
            types="im,mpim,private_channel",
            db=db,
            label="user",
        )
    else:
        logger.info(
            "SLACK_USER_TOKEN not set — person-to-person DMs will not be synced. "
            "Add xoxp-... token to .env to enable."
        )

    logger.info("Slack history sync complete — %d new messages stored", total)
    return total


async def _sync_with_token(token: str, types: str, db: AsyncSession, label: str) -> int:
    """Sync all conversations accessible with the given token."""
    client = WebClient(token=token)
    total_saved = 0

    try:
        channels = []
        cursor = None
        while True:
            resp = client.conversations_list(
                types=types,
                exclude_archived=True,
                limit=200,
                cursor=cursor,
            )
            for ch in resp.get("channels", []):
                # For bot token, only include channels the bot is a member of.
                # User token always returns channels the user is in.
                if label == "bot" and not ch.get("is_member"):
                    continue
                channels.append(ch)
            cursor = resp.get("response_metadata", {}).get("next_cursor")
            if not cursor:
                break

        logger.info("[%s token] Found %d conversations to sync", label, len(channels))

        for ch in channels:
            saved = await _fetch_channel_history(client, ch["id"], db)
            total_saved += saved

    except SlackApiError as e:
        logger.error("[%s token] Error listing conversations: %s", label, e)

    return total_saved


async def _fetch_channel_history(client: WebClient, channel_id: str, db: AsyncSession) -> int:
    """Fetch and store message history for a single channel or DM."""
    saved = 0
    try:
        cursor = None
        while True:
            resp = client.conversations_history(
                channel=channel_id,
                limit=200,
                cursor=cursor,
            )
            for msg in resp.get("messages", []):
                subtype = msg.get("subtype", "")
                if subtype in ("channel_join", "channel_leave", "bot_message", "message_deleted"):
                    continue
                if msg.get("bot_id"):
                    continue

                text = msg.get("text", "").strip()
                if not text:
                    continue

                clean_text = normalize_text(text)
                if not clean_text:
                    continue

                user_id = msg.get("user", "")
                sender_name = get_user_name(user_id) if user_id else "Unknown"
                ts = msg.get("ts", "")
                conv_key = _conversation_key(channel_id, msg)

                try:
                    dt = datetime.fromtimestamp(float(ts), tz=timezone.utc)
                except (ValueError, TypeError):
                    dt = datetime.now(timezone.utc)

                message = await message_service.save_message(
                    channel="slack",
                    raw_text=clean_text,
                    timestamp=dt,
                    db=db,
                    external_id=ts,
                    sender_name=sender_name,
                    conversation_key=conv_key,
                )
                if message:
                    await pipeline_service.process_message(message.id, db)
                    saved += 1

            cursor = resp.get("response_metadata", {}).get("next_cursor")
            if not cursor:
                break

    except SlackApiError as e:
        logger.warning("Could not fetch history for channel %s: %s", channel_id, e)

    return saved
