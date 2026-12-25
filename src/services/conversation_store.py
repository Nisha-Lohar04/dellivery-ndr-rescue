
import json
import sqlite3
import uuid

from pathlib import Path
from contextlib import closing


class ConversationStore:

    def __init__(self, db_path="data/conversations.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self):
        return sqlite3.connect(self.db_path)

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
            connection.commit()

    def create(self, shipment):
        conversation_id = str(uuid.uuid4())

        customer = shipment.get("customer", {})

        language = (
            customer.get("preferred_language") or "en"
        )

        with closing(self._connect()) as connection:
            connection.execute(
                """
                INSERT INTO conversations (
                    conversation_id,
                    awb,
                    reason_code,
                    language,
                    customer_name,
                    customer_turns,
                    details,
                    status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    conversation_id,
                    shipment["awb"],
                    shipment["reason_code"],
                    language,
                    customer.get("name"),
                    json.dumps([]),
                    json.dumps({}),
                    "active"
                )
            )
            connection.commit()

        return self.get(conversation_id)

    def get(self, conversation_id):
        with closing(self._connect()) as connection:
            connection.row_factory = sqlite3.Row

            row = connection.execute(
                """
                SELECT * FROM conversations
                WHERE conversation_id = ?
                """,
                (conversation_id,)
            ).fetchone()

        if row is None:
            return None

        result = dict(row)
        result["customer_turns"] = json.loads(
            result["customer_turns"]
        )
        result["details"] = json.loads(
            result["details"]
        )

        return result

    def add_customer_message(self, conversation_id, message):
        conversation = self.get(conversation_id)

        if conversation is None:
            return None

        conversation["customer_turns"].append(message)

        with closing(self._connect()) as connection:
            connection.execute(
                """
                UPDATE conversations
                SET customer_turns = ?
                WHERE conversation_id = ?
                """,
                (
                    json.dumps(conversation["customer_turns"]),
                    conversation_id
                )
            )
            connection.commit()

        return self.get(conversation_id)

    def update_details(self, conversation_id, details):
        with closing(self._connect()) as connection:
            connection.execute(
                """
                UPDATE conversations
                SET details = ?
                WHERE conversation_id = ?
                """,
                (
                    json.dumps(details),
                    conversation_id
                )
            )
            connection.commit()

    def close(self, conversation_id):
        with closing(self._connect()) as connection:
            connection.execute(
                """
                UPDATE conversations
                SET status = 'closed'
                WHERE conversation_id = ?
                """,
                (conversation_id,)
            )
            connection.commit()
