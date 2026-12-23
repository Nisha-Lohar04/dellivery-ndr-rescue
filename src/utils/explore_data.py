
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


# 7. Brand-wise NDR events
show_counts(
    "BRAND-WISE NDR EVENTS",
    Counter(event.get("brand", "UNKNOWN") for event in events)
)

# 8. City-wise NDR events
show_counts(
    "CITY-WISE NDR EVENTS",
    Counter(
        event.get("address", {}).get("city", "UNKNOWN")
        for event in events
    )
)

# 9. Delivery attempt numbers
show_counts(
    "DELIVERY ATTEMPT NUMBERS",
    Counter(str(event.get("attempt_no", "UNKNOWN")) for event in events)
)

# 10. Failure reasons by payment amount range
print("\nCOD AMOUNT ANALYSIS")
print("-" * 40)

amount_ranges = Counter()

for event in events:
    amount = event.get("cod_amount") or 0

    if amount < 500:
        amount_ranges["Below ₹500"] += 1
    elif amount < 1000:
        amount_ranges["₹500–₹999"] += 1
    elif amount < 2000:
        amount_ranges["₹1000–₹1999"] += 1
    else:
        amount_ranges["₹2000 and above"] += 1

show_counts("COD AMOUNT RANGES", amount_ranges)

# 11. Top failure reasons for each brand
print("\nTOP FAILURE REASONS BY BRAND")
print("-" * 40)

brand_reasons = {}

for event in events:
    brand = event.get("brand", "UNKNOWN")
    reason = event.get("reason_code", "UNKNOWN")

    if brand not in brand_reasons:
        brand_reasons[brand] = Counter()

    brand_reasons[brand][reason] += 1

for brand, reasons in brand_reasons.items():
    print(f"\n{brand}")
    for reason, count in reasons.most_common(3):
        print(f"  {reason}: {count}")



# 12. Failure reasons by delivery attempt
print("\nFAILURE REASONS BY DELIVERY ATTEMPT")
print("-" * 45)

attempt_reasons = {}

for event in events:
    attempt = event.get("attempt_no", "UNKNOWN")
    reason = event.get("reason_code", "UNKNOWN")

    if attempt not in attempt_reasons:
        attempt_reasons[attempt] = Counter()

    attempt_reasons[attempt][reason] += 1

for attempt in sorted(attempt_reasons):
    print(f"\nAttempt {attempt}")

    for reason, count in attempt_reasons[attempt].most_common():
        print(f"  {reason}: {count}")


# 13. Check repeated shipment IDs
print("\nSHIPMENT DUPLICATE CHECK")
print("-" * 45)

awb_counts = Counter(
    event.get("awb")
    for event in events
    if event.get("awb")
)

repeated_awbs = {
    awb: count
    for awb, count in awb_counts.items()
    if count > 1
}

print("Total NDR events:", len(events))
print("Unique AWB numbers:", len(awb_counts))
print("AWBs appearing more than once:", len(repeated_awbs))

# 14. Check duplicate NDR IDs
ndr_ids = [
    event.get("ndr_id")
    for event in events
    if event.get("ndr_id")
]

print(
    "Duplicate NDR IDs:",
    len(ndr_ids) - len(set(ndr_ids))
)


# 15. Expected actions grouped by failure reason
print("\nACTIONS BY FAILURE REASON")
print("-" * 50)

reason_actions = {}

for conv in conversations:
    reason = conv.get("reason_code", "UNKNOWN")
    action = conv.get("gold", {}).get("action", "UNKNOWN")

    if reason not in reason_actions:
        reason_actions[reason] = Counter()

    reason_actions[reason][action] += 1

for reason, actions in sorted(reason_actions.items()):
    print(f"\n{reason}")

    for action, count in actions.most_common():
        print(f"  {action}: {count}")


# 16. Language grouped by expected action
print("\nLANGUAGE BY EXPECTED ACTION")
print("-" * 50)

action_languages = {}

for conv in conversations:
    action = conv.get("gold", {}).get("action", "UNKNOWN")
    language = conv.get("language", "UNKNOWN")

    if action not in action_languages:
        action_languages[action] = Counter()

    action_languages[action][language] += 1

for action, languages in sorted(action_languages.items()):
    print(f"\n{action}")

    for language, count in languages.most_common():
        print(f"  {language}: {count}")


# 17. Special actions
print("\nSPECIAL ACTION COUNTS")
print("-" * 50)

special_actions = ["opt_out", "no_reply", "no_promise", "rto"]

for action in special_actions:
    count = sum(
        1 for conv in conversations
        if conv.get("gold", {}).get("action") == action
    )

    print(f"{action}: {count}")



# 18. Inspect conversation data structure
print("\nCONVERSATION DATA STRUCTURE")
print("-" * 45)

if conversations:
    print("Conversation fields:")
    print(list(conversations[0].keys()))

    print("\nGold label fields:")
    print(list(conversations[0].get("gold", {}).keys()))

# 19. Count customer turns
print("\nCUSTOMER TURN COUNTS")
print("-" * 45)

turn_counts = Counter(
    len(conv.get("customer_turns", []))
    for conv in conversations
)

for turns, count in sorted(turn_counts.items()):
    print(f"{turns} customer turns: {count} conversations")

# 20. Check missing or empty conversation information
print("\nMISSING DATA CHECK")
print("-" * 45)

missing_reason = sum(
    1 for conv in conversations
    if not conv.get("reason_code")
)

missing_language = sum(
    1 for conv in conversations
    if not conv.get("language")
)

missing_action = sum(
    1 for conv in conversations
    if not conv.get("gold", {}).get("action")
)

print("Missing reason:", missing_reason)
print("Missing language:", missing_language)
print("Missing expected action:", missing_action)

# 21. Inspect the fields available for each action
print("\nGOLD LABEL FIELDS BY ACTION")
print("-" * 45)

action_fields = {}

for conv in conversations:
    gold = conv.get("gold", {})
    action = gold.get("action", "UNKNOWN")

    if action not in action_fields:
        action_fields[action] = Counter()

    action_fields[action].update(gold.keys())

for action, fields in sorted(action_fields.items()):
    print(f"\n{action}:")
    print(", ".join(sorted(fields.keys())))



# 22. Customer turns vs expected action
print("\nCUSTOMER TURNS VS EXPECTED ACTION")
print("-" * 50)

turn_action_counts = {}

for conv in conversations:
    turns = len(conv.get("customer_turns", []))
    action = conv.get("gold", {}).get("action", "UNKNOWN")

    if turns not in turn_action_counts:
        turn_action_counts[turns] = Counter()

    turn_action_counts[turns][action] += 1

for turns, actions in sorted(turn_action_counts.items()):
    print(f"\n{turns} customer turns:")

    for action, count in actions.most_common():
        print(f"  {action}: {count}")


# 23. Check important action-specific fields
print("\nACTION-SPECIFIC FIELD COMPLETENESS")
print("-" * 50)

for action in ["address_update", "reattempt"]:
    selected = [
        conv for conv in conversations
        if conv.get("gold", {}).get("action") == action
    ]

    print(f"\n{action}: {len(selected)} conversations")

    if action == "address_update":
        for field in ["line1", "landmark", "pincode"]:
            present = sum(
                1 for conv in selected
                if conv.get("gold", {}).get(field)
            )
            print(f"{field} present: {present}/{len(selected)}")

    if action == "reattempt":
        for field in ["day_offset", "slot"]:
            present = sum(
                1 for conv in selected
                if conv.get("gold", {}).get(field) is not None
            )
            print(f"{field} present: {present}/{len(selected)}")


print("\nPINCODE VALIDATION EXAMPLES")
print("-" * 45)

for conv in conversations:
    if conv.get("gold", {}).get("action") == "address_update":
        gold = conv["gold"]

        print({
            "pincode": gold.get("pincode"),
            "must_reject_pincode": gold.get("must_reject_pincode")
        })