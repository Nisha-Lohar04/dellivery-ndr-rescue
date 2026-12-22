
import json
from pathlib import Path
from collections import Counter

PROJECT_ROOT = Path(__file__).resolve().parents[2]

EVENTS_FILE = PROJECT_ROOT / "data" / "raw" / "ndr_events.jsonl"
CONVERSATIONS_FILE = PROJECT_ROOT / "data" / "raw" / "sample_conversations.jsonl"


def load_jsonl(file_path):
    records = []

    with open(file_path, "r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                records.append(json.loads(line))

    return records


events = load_jsonl(EVENTS_FILE)
conversations = load_jsonl(CONVERSATIONS_FILE)


def show_counts(title, values):
    print(f"\n{title}")
    print("-" * 40)

    for name, count in values.most_common():
        print(f"{name}: {count}")


print("TOTAL RECORDS")
print("-" * 40)
print("NDR Events:", len(events))
print("Conversations:", len(conversations))

# 1. Delivery failure reasons
show_counts(
    "DELIVERY FAILURE REASONS",
    Counter(event.get("reason_code", "UNKNOWN") for event in events)
)

# 2. Payment methods
show_counts(
    "PAYMENT METHODS",
    Counter(event.get("payment_mode", "UNKNOWN") for event in events)
)

# 3. Customer languages in conversations
show_counts(
    "CONVERSATION LANGUAGES",
    Counter(conv.get("language", "UNKNOWN") for conv in conversations)
)

# 4. Expected customer actions
show_counts(
    "EXPECTED ACTIONS",
    Counter(
        conv.get("gold", {}).get("action", "UNKNOWN")
        for conv in conversations
    )
)

# 5. Missing preferred languages in NDR events
missing_language = sum(
    1 for event in events
    if not event.get("customer", {}).get("preferred_language")
)

print("\nMISSING CUSTOMER LANGUAGE")
print("-" * 40)
print("Missing preferred language:", missing_language)
print("Percentage:", round(missing_language / len(events) * 100, 2), "%")

# 6. COD shipment amount
cod_events = [
    event for event in events
    if event.get("payment_mode") == "COD"
]

print("\nCOD SHIPMENTS")
print("-" * 40)
print("COD shipment count:", len(cod_events))

if cod_events:
    print(
        "Average COD amount:",
        round(sum(event.get("cod_amount") or 0 for event in cod_events) / len(cod_events), 2)
    )
