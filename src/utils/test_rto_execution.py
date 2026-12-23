import unittest
from src.services.rto_service import execute_rto


class MockTMSClient:
    def __init__(self, shipment, should_fail=False):
        self.shipment = shipment
        self.should_fail = should_fail
        self.post_called = False
        self.get_called = False

    def get_shipment(self, awb):
        self.get_called = True
        return self.shipment

    def post(self, endpoint, payload, idempotency_key):
        self.post_called = True

        if self.should_fail:
            raise Exception("TMS API failure")

        return {"message": "RTO accepted"}


class TestRTOExecution(unittest.TestCase):

    def setUp(self):
        self.shipment = {
            "status": "NDR",
            "opted_out": False
        }

    def test_successful_rto(self):
        client = MockTMSClient(self.shipment)

        result = execute_rto(
            "TEST123", client, "key-1", customer_refused=True
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["status"], "rto_submitted")
        self.assertTrue(client.post_called)

    def test_confirmation_required(self):
        client = MockTMSClient(self.shipment)

        result = execute_rto("TEST123", client, "key-2")

        self.assertEqual(
            result["status"], "customer_confirmation_required"
        )
        self.assertFalse(client.get_called)
        self.assertFalse(client.post_called)

    def test_opted_out_shipment(self):
        shipment = {**self.shipment, "opted_out": True}
        client = MockTMSClient(shipment)

        result = execute_rto(
            "TEST123", client, "key-3", customer_refused=True
        )

        self.assertEqual(result["status"], "blocked_opt_out")
        self.assertFalse(client.post_called)

    def test_ineligible_status(self):
        shipment = {**self.shipment, "status": "DELIVERED"}
        client = MockTMSClient(shipment)

        result = execute_rto(
            "TEST123", client, "key-4", customer_refused=True
        )

        self.assertEqual(result["status"], "ineligible_status")
        self.assertFalse(client.post_called)

    def test_tms_failure(self):
        client = MockTMSClient(self.shipment, should_fail=True)

        with self.assertRaises(Exception):
            execute_rto(
                "TEST123", client, "key-5", customer_refused=True
            )

        self.assertTrue(client.post_called)


if __name__ == "__main__":
    unittest.main()