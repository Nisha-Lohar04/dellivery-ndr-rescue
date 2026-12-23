import unittest
from src.services.prepaid_service import convert_to_prepaid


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

        return {"message": "Prepaid conversion accepted"}


class TestPrepaidExecution(unittest.TestCase):

    def setUp(self):
        self.shipment = {
            "status": "NDR",
            "opted_out": False,
            "payment_mode": "COD"
        }

    def test_successful_conversion(self):
        client = MockTMSClient(self.shipment)

        result = convert_to_prepaid(
            "TEST123", client, "key-1", customer_consented=True
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["status"], "prepaid_conversion_submitted")
        self.assertTrue(client.post_called)

    def test_consent_required(self):
        client = MockTMSClient(self.shipment)

        result = convert_to_prepaid(
            "TEST123", client, "key-2"
        )

        self.assertEqual(result["status"], "consent_required")
        self.assertFalse(client.get_called)
        self.assertFalse(client.post_called)

    def test_opted_out_shipment(self):
        shipment = {**self.shipment, "opted_out": True}
        client = MockTMSClient(shipment)

        result = convert_to_prepaid(
            "TEST123", client, "key-3", customer_consented=True
        )

        self.assertEqual(result["status"], "blocked_opt_out")
        self.assertFalse(client.post_called)

    def test_ineligible_status(self):
        shipment = {**self.shipment, "status": "DELIVERED"}
        client = MockTMSClient(shipment)

        result = convert_to_prepaid(
            "TEST123", client, "key-4", customer_consented=True
        )

        self.assertEqual(result["status"], "ineligible_status")
        self.assertFalse(client.post_called)

    def test_already_prepaid(self):
        shipment = {**self.shipment, "payment_mode": "prepaid"}
        client = MockTMSClient(shipment)

        result = convert_to_prepaid(
            "TEST123", client, "key-5", customer_consented=True
        )

        self.assertEqual(result["status"], "already_prepaid")
        self.assertFalse(client.post_called)

    def test_unsupported_payment_mode(self):
        shipment = {**self.shipment, "payment_mode": "other"}
        client = MockTMSClient(shipment)

        result = convert_to_prepaid(
            "TEST123", client, "key-6", customer_consented=True
        )

        self.assertEqual(result["status"], "unsupported_payment_mode")
        self.assertFalse(client.post_called)

    def test_tms_failure(self):
        client = MockTMSClient(self.shipment, should_fail=True)

        with self.assertRaises(Exception):
            convert_to_prepaid(
                "TEST123", client, "key-7", customer_consented=True
            )

        self.assertTrue(client.post_called)


if __name__ == "__main__":
    unittest.main()