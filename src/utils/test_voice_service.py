import unittest
from unittest.mock import patch, Mock

from src.services.voice_service import place_delivery_voice_call


class TestVoiceService(unittest.TestCase):

    @patch.dict("os.environ", {"TWILIO_ENABLED": "false"}, clear=True)
    def test_disabled_returns_skipped(self):
        result = place_delivery_voice_call("+919876543210")

        self.assertEqual(result["status"], "skipped_disabled")

    @patch.dict("os.environ", {
        "TWILIO_ENABLED": "true"
    }, clear=True)
    def test_missing_credentials_returns_skipped(self):
        result = place_delivery_voice_call("+919876543210")

        self.assertEqual(result["status"], "skipped_missing_config")

    @patch.dict("os.environ", {
        "TWILIO_ENABLED": "true",
        "TWILIO_ACCOUNT_SID": "test_sid",
        "TWILIO_AUTH_TOKEN": "test_token",
        "TWILIO_FROM_NUMBER": "+15005550006"
    }, clear=True)
    def test_invalid_phone_is_rejected(self):
        result = place_delivery_voice_call("invalid-number")

        self.assertEqual(result["status"], "skipped_invalid_number")

    @patch("src.services.voice_service.requests.post")
    @patch.dict("os.environ", {
        "TWILIO_ENABLED": "true",
        "TWILIO_ACCOUNT_SID": "test_sid",
        "TWILIO_AUTH_TOKEN": "test_token",
        "TWILIO_FROM_NUMBER": "+15005550006"
    }, clear=True)
    def test_successful_call_submission(self, mock_post):
        response = Mock()
        response.json.return_value = {"sid": "TEST_CALL_SID"}
        response.raise_for_status.return_value = None
        mock_post.return_value = response

        result = place_delivery_voice_call(
            "+919876543210",
            language="en"
        )

        self.assertEqual(result["status"], "submitted")
        self.assertEqual(result["call_sid"], "TEST_CALL_SID")
        mock_post.assert_called_once()

    @patch("src.services.voice_service.requests.post")
    @patch.dict("os.environ", {
        "TWILIO_ENABLED": "true",
        "TWILIO_ACCOUNT_SID": "test_sid",
        "TWILIO_AUTH_TOKEN": "test_token",
        "TWILIO_FROM_NUMBER": "+15005550006"
    }, clear=True)
    def test_twilio_request_failure(self, mock_post):
        import requests

        mock_post.side_effect = requests.RequestException("Test failure")

        result = place_delivery_voice_call("+919876543210")

        self.assertEqual(result["status"], "failed")


if __name__ == "__main__":
    unittest.main()
