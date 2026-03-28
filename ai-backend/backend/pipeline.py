import json
import os
import re
from anthropic import Anthropic
from dotenv import load_dotenv
import task_store
import pending_store
import activity_log

load_dotenv()

client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

HAIKU_MODEL = "claude-haiku-4-5-20251001"
SONNET_MODEL = "claude-sonnet-4-20250514"

STAGE1_SYSTEM = """You decide if a chat message could affect a task in any way. Reply YES or NO only.

Say YES if the message does ANY of:
- Assigns, requests, or delegates work to someone
- Reports work done, in progress, or started — any tense ("discussed with X", "checked it", "done", "I'll handle it")
- Mentions a deadline, timeline, availability, or urgency — even casually ("next Monday", "within 2 hours", "before EOD", "you can do it next week")
- Adds details, requirements, or specs to ongoing work
- References rescheduling, priority change, or reassignment of any work
- Implies a task exists even without naming it explicitly (e.g. "that task", "the same thing")

Say NO only for pure small talk, greetings, reactions, or acknowledgements with zero work content (e.g. "haha", "good morning", "okay thanks", "great job").

When in doubt, say YES."""

STAGE2_SYSTEM = """You analyze a work chat message with conversation context and decide what task actions to take.
One message can affect MULTIPLE tasks. Return one action entry per affected task.

Respond with ONLY valid JSON, no other text:
{
  "actions": [
    {
      "action": "create" | "update" | "none" | "clarify",
      "task": {
        "description": "clear task description",
        "owner": "person responsible or null",
        "deadline": "deadline or null",
        "status": "pending"
      },
      "related_task_id": "exact id from existing tasks list or null",
      "updates": {
        "description": "enriched description including new details/specs or null",
        "deadline": "new deadline or null",
        "status": "pending | completed | null",
        "owner": "new owner or null"
      },
      "clarify": {
        "question": "Short question to ask the user",
        "options": [
          {
            "label": "Button text shown to user",
            "action": "create" | "update",
            "task": { "description": "...", "owner": "...", "deadline": "...", "status": "pending" },
            "related_task_id": "task id or null",
            "updates": { "description": "...", "deadline": "...", "status": "...", "owner": "..." }
          }
        ]
      }
    }
  ]
}

--- WHEN TO CREATE ---
Only when the message introduces a clearly NEW deliverable that does not semantically match any existing task.

--- WHEN TO UPDATE ---
Update (never create) when the message:
- Reports completion: past tense + task subject ("Discussed with X" → complete "Discuss with X" task, "checked it" → complete the checking task)
- Changes deadline: any timeline mention referring to existing work ("do it next week", "before Monday", "within 3 hours", "you can do that next week first Monday")
- Adds detail/specs to existing work: update the description field to include the new information
- Reassigns work or changes priority
Use semantic matching — "Discussed with Dineshnath" matches task "Discuss with Dineshnath for Jucas task". Match by meaning, not exact words.
Use conversation context to resolve pronouns ("that task", "it", "the same one") — look at recent messages to identify what is being referenced.

--- STATUS RULES ---
- Newly assigned tasks are ALWAYS status=pending, even if the task name starts with "Complete X" — that is the task name, not its current state.
- Set status=completed ONLY when someone reports that work is already finished.

--- DEADLINE EXTRACTION ---
Extract deadline from any phrasing: "within 2 hours", "next week first Monday", "before day after tomorrow", "today EOD", "by Friday". Keep it as the speaker said it — do not normalize.

--- WHEN TO CLARIFY ---
ALWAYS use action=clarify (never decide unilaterally) when:
- A message mentions additional work, requirements, or features that COULD be an enhancement to an existing task OR a brand new separate task. This is MANDATORY — do not guess, always ask.
- It's unclear whether someone is reporting completion or just describing future plans
- A task could belong to multiple people or projects

When clarifying, write a short neutral question and provide 2-3 concrete options. Each option must be a fully-formed action (create or update) with all fields filled.
Only skip clarify when the context makes the intent unambiguous (e.g. message explicitly says "add this to the existing task" or "create a new task for this").

- related_task_id MUST be the exact id string from the existing tasks list
- If nothing task-related: {"actions": [{"action": "none"}]}"""

# Per-channel message history (last 10 messages)
_channel_history = {}


def add_to_history(channel, sender, text, timestamp):
    if channel not in _channel_history:
        _channel_history[channel] = []
    _channel_history[channel].append({"sender": sender, "text": text, "timestamp": timestamp})
    _channel_history[channel] = _channel_history[channel][-10:]


def get_context(channel):
    messages = _channel_history.get(channel, [])
    return "\n".join(f"{m['sender']}: {m['text']}" for m in messages)


def _parse_json(text):
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[-1]
        text = text.rsplit("```", 1)[0].strip()
    match = re.search(r"\{.*\}", text, re.DOTALL)
    return json.loads(match.group() if match else text)


def _apply_action(entry, channel, sender, text):
    action = entry.get("action", "none")

    if action == "create":
        task_data = entry.get("task") or {}
        task = task_store.create_task(
            description=task_data.get("description", ""),
            owner=task_data.get("owner"),
            deadline=task_data.get("deadline"),
            channel=channel,
            status=task_data.get("status", "pending"),
        )
        activity_log.log_task_created(task, sender, text)
        return task, None

    elif action == "update":
        task_id = entry.get("related_task_id")
        updates = {k: v for k, v in (entry.get("updates") or {}).items() if v is not None}
        if task_id and updates:
            result = task_store.update_task(task_id, updates)
            if result:
                task, before = result
                activity_log.log_task_updated(task_id, before, task, updates, sender, text)
                return task, before
    return None, None


def stage1_is_task_related(text):
    response = client.messages.create(
        model=HAIKU_MODEL,
        max_tokens=5,
        system=STAGE1_SYSTEM,
        messages=[{"role": "user", "content": text}],
    )
    answer = response.content[0].text.strip().upper()
    return answer.startswith("YES")


def stage2_extract_action(channel, sender, text):
    context = get_context(channel)
    existing_tasks = task_store.get_all_tasks()
    tasks_summary = "\n".join(
        f"- [{t['id']}] {t['description']} (owner: {t['owner']}, deadline: {t['deadline']}, status: {t['status']})"
        for t in existing_tasks
    ) or "No existing tasks."

    user_message = f"""Existing tasks:
{tasks_summary}

Conversation context (channel: {channel}):
{context}

New message from {sender}:
{text}"""

    response = client.messages.create(
        model=SONNET_MODEL,
        max_tokens=600,
        system=STAGE2_SYSTEM,
        messages=[{"role": "user", "content": user_message}],
    )
    raw_text = response.content[0].text
    return _parse_json(raw_text), raw_text


def process_message(channel, sender, text, timestamp):
    add_to_history(channel, sender, text, timestamp)
    activity_log.log_message(sender, channel, text, timestamp)

    # Stage 1
    stage1_result = stage1_is_task_related(text)
    activity_log.log_stage1(sender, channel, text, "YES" if stage1_result else "NO")

    if not stage1_result:
        return {"stage1": "NO", "actions": [], "task": None}

    # Stage 2
    result, raw_response = stage2_extract_action(channel, sender, text)
    entries = result.get("actions", [])

    applied = []
    actions_log = []
    for entry in entries:
        action = entry.get("action", "none")

        if action == "clarify":
            clarify_data = entry.get("clarify", {})
            pending_id = pending_store.save(
                question=clarify_data.get("question", "How should I handle this?"),
                options=clarify_data.get("options", []),
                channel=channel,
                sender=sender,
                text=text,
            )
            activity_log.log_stage2(sender, channel, text, raw_response, [{"action": "clarify", "pending_id": pending_id}])
            return {
                "stage1": "YES",
                "action": "clarify",
                "pending_id": pending_id,
                "question": clarify_data.get("question"),
                "options": [o.get("label") for o in clarify_data.get("options", [])],
            }

        task, before = _apply_action(entry, channel, sender, text)
        if action != "none" and task:
            applied.append({"action": action, "task": task})
            actions_log.append({
                "action": action,
                "task_id": task.get("id"),
                "description": task.get("description"),
                "changes": entry.get("updates") if action == "update" else None,
                "before": before,
            })

    activity_log.log_stage2(sender, channel, text, raw_response, actions_log)

    if not applied:
        return {"stage1": "YES", "actions": [], "task": None}

    primary = applied[0]
    return {
        "stage1": "YES",
        "action": primary["action"],
        "task": primary["task"],
        "actions": applied,
    }


def process_clarification(pending_id, option_index):
    pending = pending_store.resolve(pending_id)
    if not pending:
        return {"error": "clarification not found or already resolved"}

    options = pending.get("options", [])
    if option_index < 0 or option_index >= len(options):
        return {"error": "invalid option index"}

    chosen = options[option_index]
    channel = pending["channel"]
    sender = pending["sender"]
    text = pending["text"]

    task, _ = _apply_action(chosen, channel, sender, f"[User chose: {chosen.get('label')}] {text}")
    action = chosen.get("action", "none")

    activity_log.log_stage2(
        sender, channel, text, f"User selected option {option_index}: {chosen.get('label')}",
        [{"action": action, "task_id": task.get("id") if task else None, "label": chosen.get("label")}]
    )

    return {
        "action": action,
        "task": task,
        "chosen_option": chosen.get("label"),
    }
