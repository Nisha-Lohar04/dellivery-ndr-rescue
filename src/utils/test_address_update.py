
import unittest

from src.services.address_update_service import update_shipment_address


class MockTMSClient:

    def __init__(self, shipment=None, serviceable=True):
        self.shipment = shipment or {
            "status": "NDR",
            "opted_out": False
        }
        self.serviceable = serviceable
        self.get_shipment_called = False
        self.post_called = False
        self.post_payload = None

    def check_pincode(self, pincode):
        return {
            "pincode": pincode,
            "valid": True,
            "serviceable": self.serviceable
        }

    def get_shipment(self, awb):
        self.get_shipment_called = True
        return self.shipment

    def post(self, endpoint, payload, idempotency_key):
        self.post_called = True
        self.post_payload = payload

        return {"message": "Mock address update accepted"}


class TestAddressUpdate(unittest.TestCase):

    def setUp(self):
        self.address = {
            "line1": "Flat 12, Example Road",
            "landmark": "Near City Mall",
            "city": "Pune",
            "pincode": "411021"
        }

    def test_successful_address_update(self):
        client = MockTMSClient()

        result = update_shipment_address(
            "TEST123", self.address, client, "address-001"
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["status"], "address_update_submitted")
        self.assertTrue(client.post_called)
        self.assertEqual(client.post_payload["city"], "Pune")

    def test_missing_city(self):
        client = MockTMSClient()
        address = self.address.copy()
        address["city"] = ""

        result = update_shipment_address(
            "TEST123", address, client, "address-002"
        )

        self.assertEqual(result["status"], "needs_details")
        self.assertFalse(client.post_called)
        self.assertFalse(client.get_shipment_called)

    def test_opted_out_shipment(self):
        client = MockTMSClient({
            "status": "NDR",
            "opted_out": True
        })

        result = update_shipment_address(
            "TEST123", self.address, client, "address-003"
        )

        self.assertEqual(result["status"], "blocked_opt_out")
        self.assertFalse(client.post_called)

    def test_ineligible_shipment(self):
        client = MockTMSClient({
            "status": "DELIVERED",
            "opted_out": False
        })

        result = update_shipment_address(
            "TEST123", self.address, client, "address-004"
        )

        self.assertEqual(result["status"], "ineligible_status")
        self.assertFalse(client.post_called)

    def test_unserviceable_pincode(self):
        client = MockTMSClient(serviceable=False)

        result = update_shipment_address(
            "TEST123", self.address, client, "address-005"
        )

        self.assertEqual(result["status"], "not_serviceable")
        self.assertFalse(client.get_shipment_called)
        self.assertFalse(client.post_called)

    def test_invalid_pincode(self):
        client = MockTMSClient()
        address = self.address.copy()
        address["pincode"] = "123"

        result = update_shipment_address(
            "TEST123", address, client, "address-006"
        )

        self.assertEqual(result["status"], "invalid_pincode")
        self.assertFalse(client.post_called)


    def test_tms_api_failure(self):
        class FailingTMSClient(MockTMSClient):

            def post(self, endpoint, payload, idempotency_key):
                self.post_called = True
                raise Exception("TMS server unavailable")

        client = FailingTMSClient()

        with self.assertRaises(Exception):
            update_shipment_address(
                "TEST123",
                self.address,
                client,
                "address-007"
            )

        self.assertTrue(client.post_called)


    def test_tms_serviceability_failure(self):
        class FailedTMSClient:
            def check_pincode(self, pincode):
                raise Exception("TMS unavailable")

        from src.services.address_validator import validate_address

        result = validate_address(
            {
                "line1": "Flat 12, MG Road",
                "landmark": "Near City Mall",
                "pincode": "411001"
            },
            tms_client=FailedTMSClient()
        )

        self.assertFalse(result["valid"])
        self.assertEqual(
            result["status"],
            "serviceability_unavailable"
        )


if __name__ == "__main__":
    unittest.main()
