import hashlib
import hmac
import re
import time

from app.config import settings
from app.utils.logger import setup_logging

logger = setup_logging("services.slack")

# In-memory cache so we don't hit Slack API on every message
_user_cache: dict[str, str] = {}


def get_user_name(user_id: str) -> str:
    """Resolve a Slack user ID to a display name. Falls back to user_id on error."""
    if not user_id:
        return "Unknown"
    if user_id in _user_cache:
        return _user_cache[user_id]
    try:
        from slack_sdk import WebClient
        client = WebClient(token=settings.SLACK_BOT_TOKEN)
        resp = client.users_info(user=user_id)
        profile = resp["user"]["profile"]
        name = profile.get("display_name") or profile.get("real_name") or user_id
        _user_cache[user_id] = name
        return name
    except Exception as e:
        logger.warning("Could not resolve Slack user %s: %s", user_id, e)
        _user_cache[user_id] = user_id
        return user_id


def verify_signature(body: bytes, timestamp: str | None, signature: str | None) -> bool:
    """
    Verify Slack request signature using HMAC-SHA256.
    https://api.slack.com/authentication/verifying-requests-from-slack
    """
    if not timestamp or not signature:
        return False

    # Reject requests older than 5 minutes (replay attack prevention)
    try:
        if abs(time.time() - float(timestamp)) > 300:
            logger.warning("Slack request timestamp too old — possible replay attack")
            return False
    except ValueError:
        return False

    sig_basestring = f"v0:{timestamp}:{body.decode('utf-8')}"
    computed = "v0=" + hmac.new(
        settings.SLACK_SIGNING_SECRET.encode(),
        sig_basestring.encode(),
        hashlib.sha256,
    ).hexdigest()

    return hmac.compare_digest(computed, signature)


def normalize_text(text: str) -> str:
    """Strip Slack-specific markup from message text."""
    # <@U12345> → @DisplayName (resolved from Slack API)
    def resolve_mention(match):
        user_id = match.group(1)
        name = get_user_name(user_id)
        return f"@{name}"
    text = re.sub(r"<@([A-Z0-9]+)>", resolve_mention, text)
    # <#C12345|channel-name> → #channel-name
    text = re.sub(r"<#[A-Z0-9]+\|([^>]+)>", r"#\1", text)
    # <https://...|label> → label
    text = re.sub(r"<https?://[^|>]+\|([^>]+)>", r"\1", text)
    # bare URLs
    text = re.sub(r"<https?://[^>]+>", "", text)
    # code blocks
    text = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
    return text.strip()


def extract_message_text(event: dict) -> str | None:
    """
    Extract usable text from a Slack message event.
    Returns None for bot messages, system events, or empty messages.
    """
    # Skip subtypes we don't want
    if event.get("subtype") in ("bot_message", "channel_join", "channel_leave", "message_deleted"):
        return None
    # Skip bot-originated messages
    if event.get("bot_id"):
        return None

    text = event.get("text", "").strip()
    if not text:
        return None

    return normalize_text(text)
