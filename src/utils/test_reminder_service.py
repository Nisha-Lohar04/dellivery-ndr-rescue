
import unittest

from src.services.reminder_service import decide_reminder_action


class TestReminderService(unittest.TestCase):

    def test_first_reminder(self):
        result = decide_reminder_action(reminder_count=0)

        self.assertEqual(result["action"], "send_reminder")
        self.assertTrue(result["send_reminder"])
        self.assertEqual(result["next_reminder_count"], 1)

    def test_no_second_reminder(self):
        result = decide_reminder_action(reminder_count=1)

        self.assertEqual(result["action"], "human_handoff")
        self.assertFalse(result["send_reminder"])
        self.assertTrue(result["handoff"])

    def test_stop_blocks_reminder(self):
        result = decide_reminder_action(
            opted_out=True,
            reminder_count=0
        )

        self.assertEqual(result["action"], "blocked_opt_out")
        self.assertFalse(result["send_reminder"])

    def test_customer_reply_blocks_reminder(self):
        result = decide_reminder_action(
            customer_replied=True,
            reminder_count=0
        )

        self.assertEqual(result["action"], "process_customer_reply")
        self.assertFalse(result["send_reminder"])

    def test_stop_has_priority(self):
        result = decide_reminder_action(
            customer_replied=True,
            opted_out=True,
            reminder_count=1
        )

        self.assertEqual(result["action"], "blocked_opt_out")
        self.assertFalse(result["send_reminder"])


if __name__ == "__main__":
    unittest.main()
