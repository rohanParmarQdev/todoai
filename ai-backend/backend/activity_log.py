import json
import os
from datetime import datetime

LOG_FILE = os.path.join(os.path.dirname(__file__), '..', 'logs', 'activity.log')


def _write(entry):
    entry["logged_at"] = datetime.utcnow().isoformat()
    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(json.dumps(entry) + '\n')


def log_message(sender, channel, text, timestamp):
    _write({
        "event": "message_received",
        "sender": sender,
        "channel": channel,
        "text": text,
        "timestamp": timestamp,
    })


def log_stage1(sender, channel, text, result):
    _write({
        "event": "stage1_screen",
        "sender": sender,
        "channel": channel,
        "text": text,
        "result": result,  # "YES" or "NO"
    })


def log_stage2(sender, channel, text, raw_response, actions_applied):
    _write({
        "event": "stage2_extraction",
        "sender": sender,
        "channel": channel,
        "text": text,
        "claude_raw_response": raw_response,
        "actions_applied": actions_applied,
    })


def log_task_created(task, triggered_by_sender, triggered_by_text):
    _write({
        "event": "task_created",
        "task_id": task["id"],
        "description": task["description"],
        "owner": task["owner"],
        "deadline": task["deadline"],
        "status": task["status"],
        "channel": task["channel"],
        "triggered_by": {
            "sender": triggered_by_sender,
            "text": triggered_by_text,
        },
    })


def log_task_updated(task_id, before, after, changes, triggered_by_sender, triggered_by_text):
    _write({
        "event": "task_updated",
        "task_id": task_id,
        "changes": changes,
        "before": before,
        "after": after,
        "triggered_by": {
            "sender": triggered_by_sender,
            "text": triggered_by_text,
        },
    })
