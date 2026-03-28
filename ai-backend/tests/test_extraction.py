import json
import os
from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '..', '.env'))

DATA_DIR = os.path.join(os.path.dirname(__file__), '..', 'data')

client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

SONNET_MODEL = "claude-sonnet-4-20250514"
HAIKU_MODEL = "claude-haiku-4-5-20251001"

TASK_EXTRACTION_PROMPT = """You analyze conversations and determine if they contain an actionable task.
An actionable task has a clear action, an identifiable owner, and ideally a deadline.
Vague statements like "we should think about this" or "let's discuss later" are NOT tasks.

Respond with ONLY valid JSON, no other text:
{"is_task": true/false, "task": "description or null", "owner": "name or null", "deadline": "deadline or null", "confidence_score": 0.0-1.0, "completion_detected": false}"""

COMPLETION_DETECTION_PROMPT = """You analyze conversations to detect if someone is reporting that a previously assigned task has been completed.

Here are the known tasks extracted from earlier conversations:
{tasks}

Given the conversation below, determine if it indicates that any of the above tasks was completed.

Respond with ONLY valid JSON, no other text:
{{"is_task": false, "task": null, "owner": null, "deadline": null, "confidence_score": 0.0-1.0, "completion_detected": true/false, "completed_task": "description of completed task or null"}}"""


def flatten_conversation(conversation):
    return "\n".join(f"{msg['sender']}: {msg['text']}" for msg in conversation)


def call_claude(model, system_prompt, user_message):
    response = client.messages.create(
        model=model,
        max_tokens=300,
        system=system_prompt,
        messages=[{"role": "user", "content": user_message}],
    )
    text = response.content[0].text.strip()
    # Strip markdown code fences if present
    if text.startswith("```"):
        text = text.split("\n", 1)[-1]
        text = text.rsplit("```", 1)[0].strip()
    # Extract JSON object in case model adds extra text
    import re
    match = re.search(r'\{.*\}', text, re.DOTALL)
    if match:
        text = match.group()
    return json.loads(text)


def run_pass(model, conversations):
    """Run Phase A (task extraction) then Phase B (completion detection)."""
    results = {}

    # Phase A: Task extraction
    print(f"\n  Phase A: Extracting tasks...")
    for item in conversations:
        cid = item["id"]
        flat = flatten_conversation(item["conversation"])
        prompt = f"Channel: {item['channel']}\n\nConversation:\n{flat}"
        try:
            result = call_claude(model, TASK_EXTRACTION_PROMPT, prompt)
            results[cid] = result
            label = "TASK" if result.get("is_task") else "no task"
            print(f"    #{cid}: {label}")
        except (json.JSONDecodeError, Exception) as e:
            results[cid] = {"error": str(e)}
            print(f"    #{cid}: JSON FAILURE - {e}")

    # Collect extracted tasks for Phase B context
    task_list = []
    for cid, r in results.items():
        if r.get("is_task"):
            task_list.append(f"- [{cid}] {r.get('task')} (owner: {r.get('owner')}, deadline: {r.get('deadline')})")
    tasks_context = "\n".join(task_list) if task_list else "No tasks found."

    # Phase B: Completion detection (only non-task conversations)
    print(f"  Phase B: Detecting completions...")
    non_task_items = [item for item in conversations if not results.get(item["id"], {}).get("is_task")]
    for item in non_task_items:
        cid = item["id"]
        if "error" in results.get(cid, {}):
            continue
        flat = flatten_conversation(item["conversation"])
        prompt = f"Channel: {item['channel']}\n\nConversation:\n{flat}"
        system = COMPLETION_DETECTION_PROMPT.format(tasks=tasks_context)
        try:
            result = call_claude(model, system, prompt)
            results[cid] = result
            if result.get("completion_detected"):
                print(f"    #{cid}: COMPLETION - {result.get('completed_task')}")
            else:
                print(f"    #{cid}: no completion")
        except (json.JSONDecodeError, Exception) as e:
            results[cid] = {"error": str(e)}
            print(f"    #{cid}: JSON FAILURE - {e}")

    return results


def compare_results(sonnet_results, haiku_results, conversations):
    total = len(conversations)
    correct = 0
    false_positives = 0
    false_negatives = 0
    json_failures = 0
    details = []

    for item in conversations:
        cid = item["id"]
        expected = sonnet_results.get(cid, {})
        actual = haiku_results.get(cid, {})

        if "error" in actual:
            json_failures += 1
            details.append({"id": cid, "status": "JSON_FAILURE", "error": actual["error"]})
            continue

        exp_task = expected.get("is_task", False)
        exp_completion = expected.get("completion_detected", False)
        act_task = actual.get("is_task", False)
        act_completion = actual.get("completion_detected", False)

        task_match = exp_task == act_task
        completion_match = exp_completion == act_completion

        if task_match and completion_match:
            correct += 1
            status = "CORRECT"
        elif act_task and not exp_task:
            false_positives += 1
            status = "FALSE_POSITIVE"
        elif not act_task and exp_task:
            false_negatives += 1
            status = "FALSE_NEGATIVE"
        else:
            status = "MISMATCH"

        details.append({
            "id": cid,
            "channel": item["channel"],
            "status": status,
            "expected": {"is_task": exp_task, "completion_detected": exp_completion},
            "actual": actual,
        })

    accuracy = (correct / total * 100) if total > 0 else 0
    return {
        "summary": {
            "total": total,
            "correct": correct,
            "false_positives": false_positives,
            "false_negatives": false_negatives,
            "json_failures": json_failures,
            "accuracy_pct": round(accuracy, 1),
        },
        "details": details,
    }


def main():
    with open(os.path.join(DATA_DIR, "conversations.json"), "r") as f:
        conversations = json.load(f)

    print(f"Loaded {len(conversations)} conversations\n")

    # Pass 1: Sonnet generates ground truth
    print(f"=== Pass 1: Ground Truth ({SONNET_MODEL}) ===")
    sonnet_results = run_pass(SONNET_MODEL, conversations)

    # Pass 2: Haiku is tested
    print(f"\n=== Pass 2: Test ({HAIKU_MODEL}) ===")
    haiku_results = run_pass(HAIKU_MODEL, conversations)

    # Compare and report
    report = compare_results(sonnet_results, haiku_results, conversations)
    s = report["summary"]

    print(f"\n{'='*50}")
    print(f"RESULTS")
    print(f"{'='*50}")
    print(f"Total: {s['total']} | Correct: {s['correct']} | FP: {s['false_positives']} | FN: {s['false_negatives']} | JSON Failures: {s['json_failures']} | Accuracy: {s['accuracy_pct']}%")

    results_path = os.path.join(DATA_DIR, "results.json")
    with open(results_path, "w") as f:
        json.dump(report, f, indent=2)
    print(f"\nFull results saved to data/results.json")


if __name__ == "__main__":
    main()
