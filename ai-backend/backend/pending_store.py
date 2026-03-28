import uuid

# pending_id -> { question, options, channel, sender, text }
_pending = {}


def save(question, options, channel, sender, text):
    pending_id = str(uuid.uuid4())[:8]
    _pending[pending_id] = {
        "id": pending_id,
        "question": question,
        "options": options,       # list of {label, action, task, related_task_id, updates}
        "channel": channel,
        "sender": sender,
        "text": text,
    }
    return pending_id


def get(pending_id):
    return _pending.get(pending_id)


def resolve(pending_id):
    return _pending.pop(pending_id, None)
