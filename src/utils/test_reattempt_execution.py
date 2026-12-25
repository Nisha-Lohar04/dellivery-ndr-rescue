import unittest
from datetime import date

from src.services.reattempt_service import schedule_reattempt


TEST_TODAY = date(2026, 12, 23)

class MockTMSClient:

    def __init__(self, shipment):
        self.shipment = shipment
        self.post_called = False

    def get_shipment(self, awb):
        return self.shipment

    def post(self, endpoint, payload, idempotency_key):
        self.post_called = True

        return {
            "message": "Mock reattempt accepted"
        }


class FailingTMSClient(MockTMSClient):

    def post(self, endpoint, payload, idempotency_key):
        self.post_called = True
        raise Exception("TMS server unavailable")



class TestReattemptExecution(unittest.TestCase):

    def test_eligible_shipment(self):
        client = MockTMSClient({
            "status": "NDR",
            "opted_out": False,
            "next_attempt": None
        })

        result = schedule_reattempt(
            "TEST123", "2026-12-24", "evening",
            client, "test-001",today=TEST_TODAY
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["status"], "reattempt_submitted")
        self.assertTrue(client.post_called)

    def test_opted_out_shipment(self):
        client = MockTMSClient({
            "status": "NDR",
            "opted_out": True,
            "next_attempt": None
        })

        result = schedule_reattempt(
            "TEST123", "2026-12-24", "evening",
            client, "test-002",today=TEST_TODAY
        )

        self.assertEqual(result["status"], "blocked_opt_out")
        self.assertFalse(client.post_called)

    def test_already_scheduled_shipment(self):
        client = MockTMSClient({
            "status": "NDR",
            "opted_out": False,
            "next_attempt": "2026-12-24"
        })

        result = schedule_reattempt(
            "TEST123", "2026-12-24", "evening",
            client, "test-003",today=TEST_TODAY
        )

        self.assertEqual(result["status"], "already_scheduled")
        self.assertFalse(client.post_called)

    def test_ineligible_shipment_status(self):
        client = MockTMSClient({
            "status": "DELIVERED",
            "opted_out": False,
            "next_attempt": None
        })

        result = schedule_reattempt(
            "TEST123", "2026-12-24", "evening",
            client, "test-004",today=TEST_TODAY
        )

        self.assertEqual(result["status"], "ineligible_status")
        self.assertFalse(client.post_called)

    def test_invalid_date(self):
        client = MockTMSClient({
            "status": "NDR",
            "opted_out": False,
            "next_attempt": None
        })

        result = schedule_reattempt(
            "TEST123", "2026-12-28", "evening",
            client, "test-005",today=TEST_TODAY
        )

        self.assertEqual(result["status"], "validation_failed")
        self.assertFalse(client.post_called)

    
    def test_tms_api_failure(self):

        client = FailingTMSClient({
            "status": "NDR",
            "opted_out": False,
            "next_attempt": None
        })

        with self.assertRaises(Exception):
            schedule_reattempt(
                "TEST123",
                "2026-12-24",
                "evening",
                client,
                "test-006",
                today=TEST_TODAY
            )

        self.assertTrue(client.post_called)



if __name__ == "__main__":
    unittest.main()
