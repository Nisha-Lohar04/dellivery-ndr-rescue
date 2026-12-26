import hashlib
import sqlite3
from pathlib import Path
from contextlib import closing


class ReminderStore:
    def __init__(self, db_path="data/reminders.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize_database()

    def _connect(self):
        return sqlite3.connect(self.db_path, timeout=10)

    def _initialize_database(self):
        with closing(self._connect()) as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS reminder_tracking (
                    conversation_key TEXT PRIMARY KEY,
                    reminder_count INTEGER NOT NULL DEFAULT 0
                        CHECK (reminder_count IN (0, 1))
                )
            """)

            connection.execute("""
                CREATE TABLE IF NOT EXISTS voice_call_tracking (
                    conversation_key TEXT PRIMARY KEY,
                    attempted INTEGER NOT NULL DEFAULT 0
                        CHECK (attempted IN (0, 1))
                )
            """)
            connection.commit()

    def _hash_conversation_id(self, conversation_id):
        if not isinstance(conversation_id, str) or not conversation_id.strip():
            raise ValueError("A valid conversation ID is required")

        return hashlib.sha256(
            conversation_id.strip().encode("utf-8")
        ).hexdigest()

    def get_reminder_count(self, conversation_id):
        key = self._hash_conversation_id(conversation_id)

        with closing(self._connect()) as connection:
            row = connection.execute(
                """
                SELECT reminder_count
                FROM reminder_tracking
                WHERE conversation_key = ?
                """,
                (key,)
            ).fetchone()

        return row[0] if row else 0

    def record_reminder_sent(self, conversation_id):
        key = self._hash_conversation_id(conversation_id)

        with closing(self._connect()) as connection:
            connection.execute("BEGIN IMMEDIATE")

            connection.execute(
                """
                INSERT OR IGNORE INTO reminder_tracking
                (conversation_key, reminder_count)
                VALUES (?, 0)
                """,
                (key,)
            )

            cursor = connection.execute(
                """
                UPDATE reminder_tracking
                SET reminder_count = 1
                WHERE conversation_key = ?
                AND reminder_count = 0
                """,
                (key,)
            )

            connection.commit()
            return cursor.rowcount == 1

    def record_voice_call_attempted(self, conversation_id):
        key = self._hash_conversation_id(conversation_id)

        with closing(self._connect()) as connection:
            connection.execute("BEGIN IMMEDIATE")

            cursor = connection.execute(
                """
                INSERT OR IGNORE INTO voice_call_tracking
                (conversation_key, attempted)
                VALUES (?, 1)
                """,
                (key,)
            )

            connection.commit()
            return cursor.rowcount == 1
