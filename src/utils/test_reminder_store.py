
import tempfile
import unittest
from pathlib import Path

from src.services.reminder_store import ReminderStore


class TestReminderStore(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_reminders.db"
        self.store = ReminderStore(self.db_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_new_conversation_starts_at_zero(self):
        self.assertEqual(
            self.store.get_reminder_count("conversation-1"), 0
        )

    def test_reminder_count_is_saved(self):
        self.assertTrue(
            self.store.record_reminder_sent("conversation-1")
        )
        self.assertEqual(
            self.store.get_reminder_count("conversation-1"), 1
        )

    def test_duplicate_reminder_is_blocked(self):
        self.store.record_reminder_sent("conversation-1")

        self.assertFalse(
            self.store.record_reminder_sent("conversation-1")
        )
        self.assertEqual(
            self.store.get_reminder_count("conversation-1"), 1
        )

    def test_count_survives_new_store_instance(self):
        self.store.record_reminder_sent("conversation-1")

        new_store = ReminderStore(self.db_path)

        self.assertEqual(
            new_store.get_reminder_count("conversation-1"), 1
        )

    def test_conversations_are_tracked_separately(self):
        self.store.record_reminder_sent("conversation-1")

        self.assertEqual(
            self.store.get_reminder_count("conversation-1"), 1
        )
        self.assertEqual(
            self.store.get_reminder_count("conversation-2"), 0
        )

    def test_empty_conversation_id_is_rejected(self):
        with self.assertRaises(ValueError):
            self.store.get_reminder_count("")

    def test_first_voice_call_attempt_is_allowed(self):
        self.assertTrue(
            self.store.record_voice_call_attempted("conversation-1")
        )

    def test_duplicate_voice_call_attempt_is_blocked(self):
        self.store.record_voice_call_attempted("conversation-1")

        self.assertFalse(
            self.store.record_voice_call_attempted("conversation-1")
        )

    def test_voice_attempt_is_tracked_per_conversation(self):
        self.assertTrue(
            self.store.record_voice_call_attempted("conversation-1")
        )
        self.assertTrue(
            self.store.record_voice_call_attempted("conversation-2")
        )

    def test_voice_attempt_survives_new_store_instance(self):
        self.store.record_voice_call_attempted("conversation-1")

        new_store = ReminderStore(self.db_path)

        self.assertFalse(
            new_store.record_voice_call_attempted("conversation-1")
        )
        
if __name__ == "__main__":
    unittest.main()
