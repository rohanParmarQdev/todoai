"""
Synchronous HTTP client for communicating with the FastAPI backend.
Streamlit is not async, so all calls are synchronous httpx.
"""

import httpx

BASE_URL = "http://localhost:8000/api/v1"
TIMEOUT = 10.0


def _get(path: str, params: dict = None) -> dict | list | None:
    try:
        r = httpx.get(f"{BASE_URL}{path}", params=params, timeout=TIMEOUT)
        r.raise_for_status()
        return r.json()
    except httpx.ConnectError:
        return None
    except Exception:
        return None


def _patch(path: str, data: dict) -> dict | None:
    try:
        r = httpx.patch(f"{BASE_URL}{path}", json=data, timeout=TIMEOUT)
        r.raise_for_status()
        return r.json()
    except Exception:
        return None


def _post(path: str, data: dict = None) -> dict | None:
    try:
        r = httpx.post(f"{BASE_URL}{path}", json=data or {}, timeout=TIMEOUT)
        r.raise_for_status()
        return r.json()
    except Exception:
        return None


# ── Public API ────────────────────────────────────────────────────────────────

def get_stats() -> dict:
    return _get("/tasks/stats") or {"total": 0, "pending": 0, "done": 0}


def get_tasks(channel: str = None, status: str = None) -> list[dict]:
    params = {}
    if channel and channel != "All":
        params["channel"] = channel.lower()
    if status and status != "All":
        params["status"] = status.upper()
    result = _get("/tasks", params=params)
    # API returns TaskListResponse: {"items": [...], "total": N}
    if isinstance(result, dict) and "items" in result:
        return result["items"]
    return result if isinstance(result, list) else []


def mark_done(task_id: str) -> bool:
    result = _patch(f"/tasks/{task_id}", {"status": "DONE"})
    return result is not None


def mark_pending(task_id: str) -> bool:
    result = _patch(f"/tasks/{task_id}", {"status": "PENDING"})
    return result is not None


def get_messages(channel: str = None, limit: int = 20) -> list[dict]:
    params = {"limit": limit}
    if channel and channel != "All":
        params["channel"] = channel.lower()
    return _get("/messages", params=params) or []


def trigger_slack_sync() -> bool:
    result = _post("/integrations/slack/sync")
    return result is not None


def trigger_gmail_sync() -> bool:
    result = _post("/integrations/gmail/sync")
    return result is not None


def get_integration_status() -> dict:
    return _get("/integrations/status") or {}


def reprocess_message(message_id: str) -> bool:
    result = _post(f"/messages/{message_id}/reprocess")
    return result is not None


def upload_audio(file_obj) -> dict | None:
    try:
        r = httpx.post(
            f"http://localhost:8000/api/v1/audio/upload-audio",
            files={"file": (file_obj.name, file_obj.read(), file_obj.type)},
            timeout=60.0,
        )
        r.raise_for_status()
        return r.json()
    except Exception:
        return None


def get_conversations(channel: str = None, limit: int = 100) -> list[dict]:
    params = {"limit": limit}
    if channel and channel != "All":
        params["channel"] = channel.lower()
    return _get("/conversations", params=params) or []


def health_check() -> bool:
    try:
        r = httpx.get("http://localhost:8000/health", timeout=3.0)
        data = r.json()
        return data.get("status") == "ok"
    except Exception:
        return False
