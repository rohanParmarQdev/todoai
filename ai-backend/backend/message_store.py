from collections import defaultdict
from datetime import datetime

_messages = defaultdict(list)


def add_message(channel, sender, text, timestamp=None):
    _messages[channel].append({
        "sender": sender,
        "text": text,
        "timestamp": timestamp or datetime.utcnow().isoformat(),
        "channel": channel,
    })


def get_messages(channel):
    return list(_messages.get(channel, []))


def reset():
    _messages.clear()
