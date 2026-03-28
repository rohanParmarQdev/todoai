from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import AsyncSessionLocal, get_db
from app.services import gmail_service, pipeline_service, slack_history_service
from app.utils.logger import setup_logging

logger = setup_logging("routes.integrations")

router = APIRouter(prefix="/integrations", tags=["integrations"])


@router.get("/status")
async def integration_status():
    """Shows which channel integrations are configured and ready."""
    return {
        "slack": {
            "configured": bool(settings.SLACK_SIGNING_SECRET),
            "user_token_configured": bool(settings.SLACK_USER_TOKEN),
            "webhook_endpoint": "POST /webhooks/slack",
            "note": "Set SLACK_SIGNING_SECRET in .env",
        },
        "gmail": {
            "configured": Path("token.json").exists(),
            "sync_endpoint": "POST /integrations/gmail/sync",
            "note": "Run scripts/generate_gmail_token.py to configure",
        },
    }


@router.get("/slack/test-dm-access")
async def test_dm_access():
    """
    Test whether the user token has the scopes needed to read person-to-person DMs.
    Call this after adding im:read + im:history User Token Scopes and reinstalling.
    """
    if not settings.SLACK_USER_TOKEN:
        return {"ok": False, "error": "SLACK_USER_TOKEN not set in .env"}

    try:
        from slack_sdk import WebClient
        from slack_sdk.errors import SlackApiError
        client = WebClient(token=settings.SLACK_USER_TOKEN)

        # Test 1: auth.test — confirms token is valid
        auth = client.auth_test()
        user_name = auth.get("user", "unknown")

        # Test 2: conversations.list(types=im) — requires im:read scope
        resp = client.conversations_list(types="im", limit=5)
        dm_channels = resp.get("channels", [])

        return {
            "ok": True,
            "authenticated_as": user_name,
            "dm_channels_found": len(dm_channels),
            "sample_dm_ids": [c["id"] for c in dm_channels[:3]],
            "note": "If dm_channels_found=0 you have no open DMs, otherwise DM sync should work.",
        }
    except Exception as e:
        return {
            "ok": False,
            "error": str(e),
            "hint": (
                "If error mentions 'missing_scope', go to api.slack.com/apps → "
                "OAuth & Permissions → User Token Scopes → add im:read and im:history → "
                "Reinstall to Workspace → copy the NEW User OAuth Token to .env"
            ),
        }


@router.post("/slack/sync")
async def slack_sync(background_tasks: BackgroundTasks):
    """
    Fetch historical messages from all Slack channels and DMs the bot is a member of.
    Triggered manually from the dashboard Refresh button or Integrations tab.
    """
    background_tasks.add_task(_sync_slack)
    logger.info("Manual Slack history sync triggered")
    return {"status": "sync triggered", "note": "fetching Slack history in background"}


async def _sync_slack() -> None:
    async with AsyncSessionLocal() as db:
        total = await slack_history_service.sync_all_channels(db)
        logger.info("Slack history sync complete: %d new message(s) stored", total)


@router.post("/gmail/sync")
async def gmail_sync(background_tasks: BackgroundTasks):
    """
    Manually trigger a Gmail poll immediately.
    Useful for testing without waiting for the scheduled poll interval.
    """
    background_tasks.add_task(_sync_gmail)
    logger.info("Manual Gmail sync triggered")
    return {"status": "sync triggered", "note": "check logs for results"}


async def _sync_gmail() -> None:
    """Background task: poll Gmail and run pipeline for each new message."""
    async with AsyncSessionLocal() as db:
        messages = await gmail_service.poll_new_messages(db)
        for message in messages:
            await pipeline_service.process_message(message.id, db)
        logger.info("Gmail sync complete: %d new message(s) processed", len(messages))
