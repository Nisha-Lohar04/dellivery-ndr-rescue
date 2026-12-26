"""Persistent conversation state and per-shipment audit timeline."""
import json
import sqlite3
import uuid
from pathlib import Path
from contextlib import closing
from datetime import datetime, timezone
import re
import os


def mask_pii(message):
    """Mask common phone numbers and email addresses in audit messages."""
    if not isinstance(message, str):
        return message

    # Mask email addresses
    message = re.sub(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        "[EMAIL]",
        message
    )

    # Mask Indian mobile numbers, with optional +91 and separators
    message = re.sub(
        r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)",
        "[PHONE]",
        message
    )

    return message

class ConversationStore:
    def __init__(self, db_path="data/conversations.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self):
        connection = sqlite3.connect(self.db_path, timeout=10)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self):
        with closing(self._connect()) as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    conversation_id TEXT PRIMARY KEY,
                    awb TEXT NOT NULL,
                    reason_code TEXT NOT NULL,
                    language TEXT NOT NULL,
                    customer_name TEXT,
                    customer_turns TEXT NOT NULL,
                    details TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'active'
                )
            """)
            connection.execute("""
                CREATE TABLE IF NOT EXISTS conversation_events (
                    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id TEXT NOT NULL,
                    awb TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    message TEXT NOT NULL DEFAULT '',
                    metadata TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL
                )
            """)
            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_events_awb_time
                ON conversation_events(awb, created_at)
            """)
            connection.commit()

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat()

    def create(self, shipment):
        conversation_id = str(uuid.uuid4())
        customer = shipment.get("customer", {}) or {}
        language = customer.get("preferred_language") or "en"
        with closing(self._connect()) as connection:
            connection.execute("""
                INSERT INTO conversations (
                    conversation_id, awb, reason_code, language,
                    customer_name, customer_turns, details, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (conversation_id, shipment["awb"],
                  shipment["reason_code"], language, customer.get("name"),
                  json.dumps([]), json.dumps({}), "active"))
            connection.commit()
        self.record_event(conversation_id, shipment["awb"], "conversation_started")
        return self.get(conversation_id)

    def get(self, conversation_id):
        with closing(self._connect()) as connection:
            row = connection.execute(
                "SELECT * FROM conversations WHERE conversation_id = ?",
                (conversation_id,)
            ).fetchone()
        if row is None:
            return None
        result = dict(row)
        result["customer_turns"] = json.loads(result["customer_turns"])
        result["details"] = json.loads(result["details"])
        return result

    def add_customer_message(self, conversation_id, message):
        with closing(self._connect()) as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT awb, customer_turns FROM conversations WHERE conversation_id = ?",
                (conversation_id,)
            ).fetchone()
            if row is None:
                connection.rollback()
                return None
            turns = json.loads(row["customer_turns"])
            turns.append(message)
            connection.execute(
                "UPDATE conversations SET customer_turns = ? WHERE conversation_id = ?",
                (json.dumps(turns, ensure_ascii=False), conversation_id)
            )
            connection.execute("""
                INSERT INTO conversation_events
                (conversation_id, awb, event_type, message, metadata, created_at)
                VALUES (?, ?, 'customer_message', ?, '{}', ?)
            """, (conversation_id, row["awb"], mask_pii(message), self._now()))
            connection.commit()
        return self.get(conversation_id)

    def add_assistant_message(self, conversation_id, message, event_type="assistant_message"):
        conversation = self.get(conversation_id)
        if conversation is None:
            return False
        self.record_event(conversation_id, conversation["awb"], event_type, message)
        return True

    def update_details(self, conversation_id, details):
        with closing(self._connect()) as connection:
            connection.execute(
                "UPDATE conversations SET details = ? WHERE conversation_id = ?",
                (json.dumps(details, ensure_ascii=False), conversation_id)
            )
            connection.commit()
        conversation = self.get(conversation_id)
        if conversation:
            self.record_event(conversation_id, conversation["awb"], "details_updated",
                              metadata={"fields": sorted(details.keys())})

    def record_event(self, conversation_id, awb, event_type, message="", metadata=None):
        with closing(self._connect()) as connection:
            connection.execute("""
                INSERT INTO conversation_events
                (conversation_id, awb, event_type, message, metadata, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (conversation_id, awb, event_type, mask_pii(message),
                    json.dumps(metadata or {}, ensure_ascii=False), self._now()))
            connection.commit()

    
    def get_timeline(self, awb, conversation_id=None):
        with closing(self._connect()) as connection:
            if conversation_id:
                rows = connection.execute("""
                    SELECT event_id, conversation_id, awb, event_type,
                           message, metadata, created_at
                    FROM conversation_events
                    WHERE awb = ? AND conversation_id = ?
                    ORDER BY event_id
                """, (awb, conversation_id)).fetchall()
            else:
                rows = connection.execute("""
                    SELECT event_id, conversation_id, awb, event_type,
                           message, metadata, created_at
                    FROM conversation_events
                    WHERE awb = ?
                    ORDER BY event_id
                """, (awb,)).fetchall()

        events = []
        for row in rows:
            item = dict(row)
            item["metadata"] = json.loads(item["metadata"])
            events.append(item)

        return events



    def list_conversations(self, status=None):
        with closing(self._connect()) as connection:
            if status:
                rows = connection.execute(
                    """
                    SELECT * FROM conversations
                    WHERE status = ?
                    ORDER BY rowid DESC
                    """,
                    (status,)
                ).fetchall()
            else:
                rows = connection.execute(
                    "SELECT * FROM conversations ORDER BY rowid DESC"
                ).fetchall()

        conversations = []
        for row in rows:
            item = dict(row)
            item["customer_turns"] = json.loads(item["customer_turns"])
            item["details"] = json.loads(item["details"])
            conversations.append(item)

        return conversations


    
    def get_metrics(self):
        conversations = self.list_conversations()
        unique_awbs = {item["awb"] for item in conversations}
        resolved_awbs = set()
        rescued_awbs = set()
        resolution_times = []

        for item in conversations:
            awb = item["awb"]
            events = self.get_timeline(awb)

            if item["status"] == "closed":
                resolved_awbs.add(awb)

                started_at = next(
                    (
                        event["created_at"]
                        for event in events
                        if event["event_type"] == "conversation_started"
                    ),
                    None
                )

                resolved_at = next(
                    (
                        event["created_at"]
                        for event in reversed(events)
                        if event["event_type"] == "status_changed"
                        and event["metadata"].get("status") == "closed"
                    ),
                    None
                )

                if started_at and resolved_at:
                    start = datetime.fromisoformat(started_at)
                    end = datetime.fromisoformat(resolved_at)
                    duration = (end - start).total_seconds()

                    if duration >= 0:
                        resolution_times.append(duration)

            if any(
                event["event_type"] == "workflow_result"
                and (
                    event["metadata"].get("status") == "success"
                    or (
                        event["metadata"].get("action") == "reattempt"
                        and event["metadata"].get("status") == "reattempt_submitted"
                    )
                )
                for event in events
            ):
                rescued_awbs.add(awb)
        prompt_tokens = 0
        completion_tokens = 0

        usage_db = Path(os.getenv("GROQ_USAGE_DB", "data/groq_usage.db"))

        if usage_db.exists():
            try:
                with sqlite3.connect(usage_db) as conn:
                    row = conn.execute("""
                        SELECT COALESCE(SUM(prompt_tokens), 0),
                               COALESCE(SUM(completion_tokens), 0)
                        FROM groq_usage
                    """).fetchone()
                    prompt_tokens, completion_tokens = row
            except sqlite3.Error:
                pass

        input_rate = os.getenv("GROQ_INPUT_COST_PER_MILLION")
        output_rate = os.getenv("GROQ_OUTPUT_COST_PER_MILLION")

        llm_cost = None
        cost_per_rescue = None

        if input_rate and output_rate and (prompt_tokens or completion_tokens):
            llm_cost = (
                prompt_tokens * float(input_rate)
                + completion_tokens * float(output_rate)
            ) / 1_000_000

            if rescued_awbs:
                cost_per_rescue = round(llm_cost / len(rescued_awbs), 6)

        total = len(unique_awbs)

        return {
            "contacted": total,
            "resolved": len(resolved_awbs),
            "rescued": len(rescued_awbs),
            "rescue_rate": round(
                len(rescued_awbs) / total * 100, 2
            ) if total else 0,
            "average_time_to_resolve_seconds": round(
                sum(resolution_times) / len(resolution_times), 2
            ) if resolution_times else 0,
                        "llm_prompt_tokens": prompt_tokens,
            "llm_completion_tokens": completion_tokens,
            "llm_cost": round(llm_cost, 6) if llm_cost is not None else None,
            "llm_cost_per_rescued_shipment": cost_per_rescue,
        }



    def set_status(self, conversation_id, status):
        allowed = {"active", "closed", "human_takeover", "opted_out"}
        if status not in allowed:
            raise ValueError("Unsupported conversation status")
        with closing(self._connect()) as connection:
            row = connection.execute(
                "SELECT awb FROM conversations WHERE conversation_id = ?",
                (conversation_id,)
            ).fetchone()
            if row is None:
                return False
            connection.execute(
                "UPDATE conversations SET status = ? WHERE conversation_id = ?",
                (status, conversation_id)
            )
            connection.commit()
        self.record_event(conversation_id, row["awb"], "status_changed",
                          metadata={"status": status})
        return True

    def close(self, conversation_id):
        return self.set_status(conversation_id, "closed")
