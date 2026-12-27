import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from src.api import main
from src.services.conversation_store import ConversationStore
from src.services.reminder_store import ReminderStore


class TestVoiceReminderWorkflow(unittest.IsolatedAsyncioTestCase):

    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db_dir = Path(self.temp.name)

        self.conversations = ConversationStore(
            self.db_dir / "conversations.db"
        )
        self.reminders = ReminderStore(
            self.db_dir / "reminders.db"
        )

        self.conversation = self.conversations.create({
            "awb": "TEST-VOICE-001",
            "reason_code": "CUSTOMER_NOT_REACHABLE",
            "customer": {
                "name": "Test Customer",
                "preferred_language": "en"
            }
        })

    async def asyncTearDown(self):
        self.temp.cleanup()

    async def test_consent_and_no_reply_trigger_one_voice_call(self):
        conversation_id = self.conversation["conversation_id"]
        phone = "+919876543210"

        with (
            patch.object(main, "conversation_store", self.conversations),
            patch.object(main, "ReminderStore", return_value=self.reminders),
            patch("src.api.main.asyncio.sleep", new_callable=AsyncMock),
            patch(
                "src.services.voice_service.place_delivery_voice_call"
            ) as mock_voice,
            patch.dict(os.environ, {"TWILIO_ENABLED": "true"})
        ):
            mock_voice.return_value = {
                "status": "submitted",
                "call_sid": "TEST_CALL_SID"
            }

            await main.send_reminder_if_no_reply(
                conversation_id,
                "TEST-VOICE-001",
                "en",
                phone,
                True
            )

        mock_voice.assert_called_once_with(phone, "en")

        updated = self.conversations.get(conversation_id)
        self.assertEqual(updated["status"], "human_takeover")

        events = self.conversations.get_timeline(
            "TEST-VOICE-001"
        )
        event_types = [event["event_type"] for event in events]

        self.assertIn("reminder_sent", event_types)
        self.assertIn("voice_call_submitted", event_types)
        self.assertIn("human_handoff", event_types)

    async def test_no_call_without_customer_consent(self):
        conversation_id = self.conversation["conversation_id"]

        with (
            patch.object(main, "conversation_store", self.conversations),
            patch.object(main, "ReminderStore", return_value=self.reminders),
            patch("src.api.main.asyncio.sleep", new_callable=AsyncMock),
            patch(
                "src.services.voice_service.place_delivery_voice_call"
            ) as mock_voice,
            patch.dict(os.environ, {"TWILIO_ENABLED": "true"})
        ):
            await main.send_reminder_if_no_reply(
                conversation_id,
                "TEST-VOICE-001",
                "en",
                "+919876543210",
                False
            )

        mock_voice.assert_not_called()

    async def test_no_call_without_phone_number(self):
        conversation_id = self.conversation["conversation_id"]

        with (
            patch.object(main, "conversation_store", self.conversations),
            patch.object(main, "ReminderStore", return_value=self.reminders),
            patch("src.api.main.asyncio.sleep", new_callable=AsyncMock),
            patch(
                "src.services.voice_service.place_delivery_voice_call"
            ) as mock_voice,
            patch.dict(os.environ, {"TWILIO_ENABLED": "true"})
        ):
            await main.send_reminder_if_no_reply(
                conversation_id,
                "TEST-VOICE-001",
                "en",
                None,
                True
            )

        mock_voice.assert_not_called()

    async def test_no_call_when_twilio_is_disabled(self):
        conversation_id = self.conversation["conversation_id"]

        with (
            patch.object(main, "conversation_store", self.conversations),
            patch.object(main, "ReminderStore", return_value=self.reminders),
            patch("src.api.main.asyncio.sleep", new_callable=AsyncMock),
            patch(
                "src.services.voice_service.place_delivery_voice_call"
            ) as mock_voice,
            patch.dict(os.environ, {"TWILIO_ENABLED": "false"})
        ):
            await main.send_reminder_if_no_reply(
                conversation_id,
                "TEST-VOICE-001",
                "en",
                "+919876543210",
                True
            )

        mock_voice.assert_not_called()

if __name__ == "__main__":
    unittest.main()
