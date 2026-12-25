
import json
from pathlib import Path

# Find the project folder
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Dataset locations
EVENTS_FILE = PROJECT_ROOT / "data" / "raw" / "ndr_events.jsonl"
CONVERSATIONS_FILE = PROJECT_ROOT / "data" / "raw" / "sample_conversations.jsonl"

# Read JSONL data
def load_jsonl(file_path):
    records = []

    with open(file_path, "r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                records.append(json.loads(line))

    return records


# Load both datasets
events = load_jsonl(EVENTS_FILE)
conversations = load_jsonl(CONVERSATIONS_FILE)

# Display basic information
print("NDR Events:", len(events))
print("Conversations:", len(conversations))

print("\nFirst NDR Event:")
print(json.dumps(events[0], indent=2, ensure_ascii=False))

print("\nFirst Conversation:")
print(json.dumps(conversations[0], indent=2, ensure_ascii=False))
