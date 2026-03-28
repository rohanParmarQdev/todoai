"""
Gmail integration service.

Setup (one-time):
  1. Download credentials.json from Google Cloud Console
  2. Run: python scripts/generate_gmail_token.py
  3. This creates token.json in the project root
  4. Token is auto-refreshed on each poll
"""

import base64
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from app.utils.logger import setup_logging

logger = setup_logging("services.gmail")

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
TOKEN_FILE = Path("token.json")
CREDENTIALS_FILE = Path("credentials.json")


def get_credentials():
    """Load credentials from token.json, refresh if expired. Returns None if not set up."""
    try:
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
    except ImportError:
        logger.error("google-auth not installed")
        return None

    if not TOKEN_FILE.exists():
        logger.warning("token.json not found — run scripts/generate_gmail_token.py")
        return None

    creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)

    if creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            TOKEN_FILE.write_text(creds.to_json())
            logger.info("Gmail token refreshed")
        except Exception as e:
            logger.error("Failed to refresh Gmail token: %s", e)
            return None

    return creds if creds.valid else None


def _extract_body(payload: dict) -> str:
    """Recursively extract plain text body from Gmail message payload."""
    mime_type = payload.get("mimeType", "")

    if mime_type == "text/plain":
        data = payload.get("body", {}).get("data", "")
        if data:
            return base64.urlsafe_b64decode(data).decode("utf-8", errors="ignore")

    for part in payload.get("parts", []):
        result = _extract_body(part)
        if result:
            return result

    return ""


async def poll_new_messages(db, since_minutes: int = 5) -> list:
    """
    Fetch emails received in the last N minutes, store as messages.
    Returns list of saved Message ORM objects.
    """
    try:
        from googleapiclient.discovery import build
    except ImportError:
        logger.error("google-api-python-client not installed")
        return []

    creds = get_credentials()
    if not creds:
        return []

    try:
        service = build("gmail", "v1", credentials=creds)
    except Exception as e:
        logger.error("Failed to build Gmail service: %s", e)
        return []

    # Fetch message IDs for recent emails
    query = f"newer_than:{since_minutes}m"
    try:
        results = service.users().messages().list(
            userId="me", q=query, maxResults=50, fields="messages(id)"
        ).execute()
    except Exception as e:
        logger.error("Gmail list failed: %s", e)
        return []

    message_ids = results.get("messages", [])
    if not message_ids:
        logger.info("Gmail poll: no new messages")
        return []

    logger.info("Gmail poll: found %d new message(s)", len(message_ids))

    from app.services.message_service import save_message

    saved = []
    for item in message_ids:
        try:
            msg_data = service.users().messages().get(
                userId="me",
                id=item["id"],
                format="full",
                fields="id,payload",
            ).execute()
        except Exception as e:
            logger.warning("Failed to fetch Gmail message %s: %s", item["id"], e)
            continue

        headers = {
            h["name"]: h["value"]
            for h in msg_data.get("payload", {}).get("headers", [])
        }
        subject = headers.get("Subject", "(no subject)")
        sender = headers.get("From", "unknown")
        body = _extract_body(msg_data.get("payload", {}))

        if not body.strip():
            logger.debug("Skipping Gmail message %s — empty body", item["id"])
            continue

        raw_text = f"Subject: {subject}\nFrom: {sender}\n\n{body.strip()}"

        message = await save_message(
            channel="gmail",
            raw_text=raw_text,
            timestamp=datetime.now(timezone.utc),
            db=db,
            external_id=item["id"],
        )
        if message:
            saved.append(message)

    return saved
