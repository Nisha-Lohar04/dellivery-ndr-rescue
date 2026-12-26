import tempfile
import unittest
from pathlib import Path
from src.services.conversation_store import ConversationStore


class TestConversationStoreAudit(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = ConversationStore(Path(self.temp.name) / "conversations.db")
        self.conversation = self.store.create({
            "awb": "TEST-AWB-1",
            "reason_code": "CUSTOMER_NOT_REACHABLE",
            "customer": {"name": "Test", "preferred_language": "ta"},
        })

    def tearDown(self):
        self.temp.cleanup()

    def test_customer_and_assistant_messages_are_audited(self):
        cid = self.conversation["conversation_id"]
        self.store.add_customer_message(cid, "நாளை வரவும்")
        self.store.add_assistant_message(cid, "உறுதிப்படுத்தவும்")
        events = self.store.get_timeline("TEST-AWB-1")
        self.assertEqual(
            [event["event_type"] for event in events],
            ["conversation_started", "customer_message", "assistant_message"],
        )

    def test_details_and_status_are_audited(self):
        cid = self.conversation["conversation_id"]
        self.store.update_details(cid, {"day_offset": 1, "slot": "evening"})
        self.store.set_status(cid, "human_takeover")
        self.assertEqual(self.store.get(cid)["status"], "human_takeover")
        events = self.store.get_timeline("TEST-AWB-1")
        self.assertEqual(events[-1]["metadata"], {"status": "human_takeover"})

    def test_timeline_is_scoped_to_shipment(self):
        self.assertEqual(len(self.store.get_timeline("UNKNOWN")), 0)


if __name__ == "__main__":
    unittest.main()
