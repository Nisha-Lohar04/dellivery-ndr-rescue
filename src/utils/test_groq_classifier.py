import os
import unittest
from unittest.mock import Mock, patch

from src.services.groq_classifier import (
    classify_intent,
    mask_for_llm,
)


class TestGroqClassifier(unittest.TestCase):

    def mock_response(self, content):
        response = Mock()
        response.raise_for_status.return_value = None
        response.json.return_value = {
            "choices": [
                {
                    "message": {
                        "content": content
                    }
                }
            ]
        }
        return response

    def test_masks_personal_and_shipment_details(self):
        message = (
            "Email test@example.com, call 9876543210, "
            "PIN 411001, reference ABC12345678"
        )

        result = mask_for_llm(message)

        self.assertNotIn("test@example.com", result)
        self.assertNotIn("9876543210", result)
        self.assertNotIn("411001", result)
        self.assertNotIn("ABC12345678", result)

        self.assertIn("[EMAIL]", result)
        self.assertIn("[PHONE]", result)
        self.assertIn("[PINCODE]", result)
        self.assertIn("[REFERENCE]", result)

    @patch("src.services.groq_classifier.requests.post")
    def test_valid_classification(self, mock_post):
        mock_post.return_value = self.mock_response(
            '{"action": "reattempt"}'
        )

        with patch.dict(os.environ, {"GROQ_API_KEY": "test-key"}):
            result = classify_intent("Please deliver tomorrow")

        self.assertEqual(result, "reattempt")
        mock_post.assert_called_once()

    @patch("src.services.groq_classifier.requests.post")
    def test_sends_masked_message_to_groq(self, mock_post):
        mock_post.return_value = self.mock_response(
            '{"action": "needs_classification"}'
        )

        message = (
            "Email test@example.com, call 9876543210, "
            "PIN 411001, reference ABC12345678"
        )

        with patch.dict(os.environ, {"GROQ_API_KEY": "test-key"}):
            classify_intent(message)

        payload = mock_post.call_args.kwargs["json"]
        sent_message = payload["messages"][1]["content"]

        self.assertNotIn("test@example.com", sent_message)
        self.assertNotIn("9876543210", sent_message)
        self.assertNotIn("411001", sent_message)
        self.assertNotIn("ABC12345678", sent_message)

    @patch("src.services.groq_classifier.requests.post")
    def test_missing_api_key_uses_fallback(self, mock_post):
        with patch.dict(os.environ, {"GROQ_API_KEY": ""}):
            result = classify_intent("Please deliver tomorrow")

        self.assertEqual(result, "needs_classification")
        mock_post.assert_not_called()

    @patch("src.services.groq_classifier.requests.post")
    def test_http_error_uses_fallback(self, mock_post):
        import requests

        mock_post.side_effect = requests.RequestException(
            "Test connection error"
        )

        with patch.dict(os.environ, {"GROQ_API_KEY": "test-key"}):
            result = classify_intent("Please deliver tomorrow")

        self.assertEqual(result, "needs_classification")

    @patch("src.services.groq_classifier.requests.post")
    def test_invalid_json_uses_fallback(self, mock_post):
        mock_post.return_value = self.mock_response("not valid JSON")

        with patch.dict(os.environ, {"GROQ_API_KEY": "test-key"}):
            result = classify_intent("Please deliver tomorrow")

        self.assertEqual(result, "needs_classification")

    @patch("src.services.groq_classifier.requests.post")
    def test_invalid_action_uses_fallback(self, mock_post):
        mock_post.return_value = self.mock_response(
            '{"action": "issue_refund"}'
        )

        with patch.dict(os.environ, {"GROQ_API_KEY": "test-key"}):
            result = classify_intent("Give me a refund")

        self.assertEqual(result, "needs_classification")


if __name__ == "__main__":
    unittest.main()
