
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
