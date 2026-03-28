"""
Replay saved conversations to the running Flask server.
Usage:
    python tests/replay.py                     # run default scenario
    python tests/replay.py --scenario filter   # run specific scenario
    python tests/replay.py --delay 1.0         # slower (default 0.5s)
    python tests/replay.py --list              # show all scenarios
"""
import argparse
import time
import requests

BASE = "http://localhost:5000"

# Each scenario is a list of (sender, channel, text) tuples
# Extracted from activity.log session 2026-03-28
SCENARIOS = {

    "full": [
        # Greetings (Stage1 NO — should be skipped)
        ("Kartik", "slack", "Hi Good morning Rohan"),
        ("Rohan",  "slack", "Hi Kartik very good morning"),
        # Kartik mentions working on task — Stage1 NO (no actionable info)
        ("Kartik", "slack", "I am working on P/L report task"),
        # Rohan sets deadline — task created
        ("Rohan",  "slack", "Great FYI today is due date for that task so complete it by today"),
        # Second task assigned
        ("Rohan",  "slack", "Also another think you need to discuss with Dineshnath for Jucas."),
        ("Kartik", "slack", "Okay I wil discuss with him soon"),
        # Enhancement — should trigger clarify (new task vs add to existing?)
        ("Rohan",  "slack", "Another thing client told that he want filter in the P/L report. so you have to add that filter in P/L report."),
        # Deadline changes
        ("Rohan",  "slack", "You can do this filter part tomorrow. That's fine"),
        ("Rohan",  "slack", "But you need to complete P/L report today eod"),
        # Vague task mention — Stage1 NO
        ("Rohan",  "slack", "There is task in jbpm"),
        ("Kartik", "slack", "Okay what is it about?"),
        # Details provided — task created
        ("Rohan",  "slack", "It is about adding masked text box in jbpm."),
        ("Rohan",  "slack", "you have to complete it before Friday"),
        ("Kartik", "slack", "Okay I will check that"),
        # Completion reported
        ("Kartik", "slack", "Discussed with Dinesh he want to discuss with you"),
        # Reassignment + deadline
        ("Rohan",  "slack", "I will discuss with him in next 4 hours"),
        ("Kartik", "slack", "He is only available for 3 hours\n\nCould you please meet him before 3 hours"),
        ("Rohan",  "slack", "Sure that's fine I will meet him before 3 hours"),
        # P/L report marked complete
        ("Kartik", "slack", "I have completed P/L report"),
        # Question about filter — no action
        ("Rohan",  "slack", "have you completed adding filter?"),
        # Task re-opened with new deadline
        ("Kartik", "slack", "No that I wil do tomorrow"),
        ("Rohan",  "slack", "Okay sure no problem"),
    ],

    # Focused scenario: just the enhancement ambiguity case
    "enhancement": [
        ("Rohan",  "slack", "Great FYI today is due date for that task so complete it by today"),
        ("Rohan",  "slack", "Another thing client told that he want filter in the P/L report. so you have to add that filter in P/L report."),
    ],

    # Focused scenario: task completion + re-open
    "completion": [
        ("Rohan",  "slack", "Also another think you need to discuss with Dineshnath for Jucas."),
        ("Kartik", "slack", "Discussed with Dinesh he want to discuss with you"),
        ("Rohan",  "slack", "I will discuss with him in next 4 hours"),
        ("Kartik", "slack", "He is only available for 3 hours\n\nCould you please meet him before 3 hours"),
        ("Kartik", "slack", "I have completed P/L report"),
        ("Rohan",  "slack", "have you completed adding filter?"),
        ("Kartik", "slack", "No that I wil do tomorrow"),
    ],
}


def send(sender, channel, text, delay):
    print(f"\n  [{channel}] {sender}: {text[:80]}{'...' if len(text) > 80 else ''}")
    try:
        r = requests.post(f"{BASE}/message", json={
            "sender": sender,
            "channel": channel,
            "text": text,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        }, timeout=30)
        data = r.json()
    except Exception as e:
        print(f"    ✗ Error: {e}")
        return

    stage1 = data.get("stage1", "?")
    action = data.get("action", "none")

    if stage1 == "NO":
        print(f"    → Stage1: NO (skipped)")
    elif action == "clarify":
        print(f"    → CLARIFY: {data.get('question')}")
        for i, opt in enumerate(data.get("options", [])):
            print(f"       [{i}] {opt}")
    else:
        actions = data.get("actions", [])
        if actions:
            for a in actions:
                t = a.get("task", {}) or {}
                print(f"    → {a['action'].upper()}: {t.get('description', '')[:60]}")
        else:
            print(f"    → Stage1: YES, no task action")

    time.sleep(delay)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario", default="full",
                        choices=list(SCENARIOS.keys()),
                        help="Which scenario to replay (default: full)")
    parser.add_argument("--delay", type=float, default=0.5,
                        help="Seconds to wait between messages (default: 0.5)")
    parser.add_argument("--list", action="store_true",
                        help="List available scenarios and exit")
    args = parser.parse_args()

    if args.list:
        for name, msgs in SCENARIOS.items():
            print(f"  {name} ({len(msgs)} messages)")
        return

    # Check server is up
    try:
        requests.get(BASE, timeout=3)
    except Exception:
        print(f"✗ Cannot reach server at {BASE}. Is it running?")
        print("  Start it with: cd backend && python app.py")
        return

    msgs = SCENARIOS[args.scenario]
    print(f"Replaying '{args.scenario}' ({len(msgs)} messages) → {BASE}")
    print("Open http://localhost:5000 in browser to watch live.\n")

    for sender, channel, text in msgs:
        send(sender, channel, text, args.delay)

    print(f"\nDone. Check http://localhost:5000 for tasks.")


if __name__ == "__main__":
    main()
