import unittest

from src.services.conversation_store import mask_pii


class TestPIIMasking(unittest.TestCase):

    def test_masks_email(self):
        result = mask_pii("Contact me at test@example.com")
        self.assertEqual(result, "Contact me at [EMAIL]")

    def test_masks_indian_phone(self):
        result = mask_pii("Call me at 9876543210")
        self.assertEqual(result, "Call me at [PHONE]")

    def test_masks_phone_with_country_code(self):
        result = mask_pii("My number is +91 9876543210")
        self.assertEqual(result, "My number is [PHONE]")

    def test_keeps_normal_text(self):
        message = "I will be available tomorrow evening."
        self.assertEqual(mask_pii(message), message)

    def test_record_event_masks_pii(self):
        import tempfile
        from src.services.conversation_store import ConversationStore

        with tempfile.TemporaryDirectory() as temp_dir:
            store = ConversationStore(
                db_path=f"{temp_dir}/test.db"
            )

            store.record_event(
                "test-conversation",
                "TEST123",
                "test_event",
                "Contact me at test@example.com or 9876543210"
            )

            events = store.get_timeline("TEST123")

            self.assertEqual(
                events[0]["message"],
                "Contact me at [EMAIL] or [PHONE]"
            )


if __name__ == "__main__":
    unittest.main()