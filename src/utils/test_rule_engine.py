
import json
import sys
from pathlib import Path
from collections import Counter, defaultdict

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from agents.rule_engine import decide_action

file_path = PROJECT_ROOT / "data" / "raw" / "sample_conversations.jsonl"

with open(file_path, "r", encoding="utf-8") as file:
    conversations = [
        json.loads(line)
        for line in file
        if line.strip()
    ]

correct = 0
failures_by_action = Counter()
failures_by_language = defaultdict(Counter)
failures_by_reason = defaultdict(Counter)
failures_by_turns = defaultdict(Counter)

for conv in conversations:
    messages = conv.get("customer_turns", [])
    reason = conv.get("reason_code")
    language = conv.get("language")
    expected = conv.get("gold", {}).get("action")

    predicted = decide_action(messages, reason)["action"]

    if predicted == expected:
        correct += 1
    else:
        failures_by_action[expected] += 1
        failures_by_language[language][expected] += 1
        failures_by_reason[reason][expected] += 1
        failures_by_turns[len(messages)][expected] += 1

print("FAILURES BY EXPECTED ACTION")
print("-" * 45)

for action, count in failures_by_action.most_common():
    print(f"{action}: {count}")

print("\nFAILURES BY LANGUAGE")
print("-" * 45)

for language, actions in sorted(failures_by_language.items()):
    print(f"\n{language}:")
    for action, count in actions.most_common():
        print(f"  {action}: {count}")

print("\nFAILURES BY DELIVERY REASON")
print("-" * 45)

for reason, actions in sorted(failures_by_reason.items()):
    print(f"\n{reason}:")
    for action, count in actions.most_common():
        print(f"  {action}: {count}")

print("\nFAILURES BY NUMBER OF CUSTOMER TURNS")
print("-" * 45)

for turns, actions in sorted(failures_by_turns.items()):
    print(f"\n{turns} turns:")
    for action, count in actions.most_common():
        print(f"  {action}: {count}")

print("\nFINAL BASELINE")
print("-" * 45)
print(f"Correct: {correct}/{len(conversations)}")
print(f"Accuracy: {correct / len(conversations) * 100:.2f}%")



print("\nFAILED REATTEMPT EXAMPLES")
print("-" * 45)

shown = 0

for conv in conversations:
    expected = conv.get("gold", {}).get("action")

    predicted = decide_action(
        conv.get("customer_turns", []),
        conv.get("reason_code")
    )["action"]

    if expected == "reattempt" and predicted != expected:
        print("\nReason:", conv.get("reason_code"))
        print("Language:", conv.get("language"))
        print("Number of turns:", len(conv.get("customer_turns", [])))
        print("Predicted:", predicted)

        shown += 1

        if shown == 5:
            break
print("\nREATTEMPT MESSAGE INSPECTION")
print("-" * 45)

shown = 0

for conv in conversations:
    expected = conv.get("gold", {}).get("action")

    predicted = decide_action(
        conv.get("customer_turns", []),
        conv.get("reason_code")
    )["action"]

    if expected == "reattempt" and predicted != "reattempt":
        print("\nLanguage:", conv.get("language"))

        for message in conv.get("customer_turns", []):
            print("Customer:", message)

        print("Expected:", expected)

        shown += 1

        if shown == 5:
            break


print("\nRTO MESSAGE INSPECTION")
print("-" * 40)

for conv in conversations:
    expected = conv.get("gold", {}).get("action")

    if expected == "rto":
        print("Language:", conv.get("language"))

        for message in conv.get("customer_turns", []):
            print("Customer:", message)

        print("Predicted:", decide_action(
            conv.get("customer_turns", []),
            conv.get("reason_code")
        )["action"])

        print("-" * 30)



print("\nPREPAID MESSAGE INSPECTION")
print("-" * 40)

for conv in conversations:
    if conv.get("gold", {}).get("action") == "prepaid":

        print("Language:", conv.get("language"))

        for message in conv.get("customer_turns", []):
            print("Customer:", message)

        print("Predicted:", decide_action(
            conv.get("customer_turns", []),
            conv.get("reason_code")
        )["action"])

        print("-" * 30)

print("\nREMAINING FAILURE INSPECTION")
print("-" * 50)

for conversation in conversations:
    expected = conversation["gold"]["action"]

    result = decide_action(
        conversation["customer_turns"],
        conversation["reason_code"]
    )

    if result["action"] != expected:
        print(f"Language: {conversation['language']}")
        print(f"Reason: {conversation['reason_code']}")
        print(f"Customer: {conversation['customer_turns']}")
        print(f"Expected: {expected}")
        print(f"Predicted: {result['action']}")
        print("-" * 40)