import uuid
from datetime import datetime

_tasks = {}


def create_task(description, owner, deadline, channel, status="pending"):
    task_id = str(uuid.uuid4())[:8]
    _tasks[task_id] = {
        "id": task_id,
        "description": description,
        "owner": owner,
        "deadline": deadline,
        "status": status,
        "channel": channel,
        "created_at": datetime.utcnow().isoformat(),
        "updated_at": datetime.utcnow().isoformat(),
    }
    return _tasks[task_id]


def update_task(task_id, updates):
    if task_id not in _tasks:
        return None
    before = dict(_tasks[task_id])
    for key, value in updates.items():
        if value is not None and key in _tasks[task_id]:
            _tasks[task_id][key] = value
    _tasks[task_id]["updated_at"] = datetime.utcnow().isoformat()
    return _tasks[task_id], before


def get_all_tasks():
    return list(_tasks.values())


def find_task_by_description(description):
    description_lower = description.lower() if description else ""
    for task in _tasks.values():
        if description_lower in task["description"].lower():
            return task
    return None
