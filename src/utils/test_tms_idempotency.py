import unittest
from unittest.mock import patch, Mock

import requests

from src.services.tms_client import TMSClient


class TestTMSIdempotency(unittest.TestCase):

    def setUp(self):
        self.client = TMSClient.__new__(TMSClient)
        self.client.base_url = "https://fake-tms.test"
        self.client.api_key = "test-key"
        self.client.headers = {
            "Authorization": "Bearer test-key",
            "Content-Type": "application/json"
        }

    @patch("src.services.tms_client.TMSClient._wait_for_rate_limit")
    @patch("src.services.tms_client.time.sleep")
    @patch("src.services.tms_client.requests.post")
    def test_retry_reuses_same_idempotency_key(
        self, mock_post, mock_sleep, mock_rate_limit
    ):
        # First request: TMS may have processed the write,
        # but the client loses the response.
        # Second request: TMS responds successfully.
        mock_post.side_effect = [
            requests.Timeout("Response lost"),
            Mock(
                status_code=200,
                headers={},
                content=b'{"success": true}',
                json=lambda: {"success": True}
            )
        ]

        result = self.client.post(
            "/v1/shipments/TEST123/reattempt",
            payload={"date": "2026-12-28", "slot": "morning"},
            idempotency_key="ndr-rescue:test-conversation:reattempt"
        )

        self.assertEqual(result, {"success": True})
        self.assertEqual(mock_post.call_count, 2)

        first_headers = mock_post.call_args_list[0].kwargs["headers"]
        second_headers = mock_post.call_args_list[1].kwargs["headers"]

        self.assertEqual(
            first_headers["Idempotency-Key"],
            second_headers["Idempotency-Key"]
        )

        self.assertEqual(
            first_headers["Idempotency-Key"],
            "ndr-rescue:test-conversation:reattempt"
        )

        self.assertEqual(
            mock_post.call_args_list[0].kwargs["json"],
            mock_post.call_args_list[1].kwargs["json"]
        )


if __name__ == "__main__":
    unittest.main()