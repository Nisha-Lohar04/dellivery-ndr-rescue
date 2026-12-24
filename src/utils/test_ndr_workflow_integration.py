
import unittest
from unittest.mock import patch

from src.services.ndr_workflow import process_ndr


class MockTMSClient:
    def __init__(self, shipment=None):
        self.shipment = shipment or {
            "status": "NDR",
            "opted_out": False,
            "payment_mode": "COD"
        }
        self.post_called = False
        self.get_called = False

    def get_shipment(self, awb):
        self.get_called = True
        return self.shipment

    def check_pincode(self, pincode):
        return {
            "valid": True,
            "serviceable": True
        }

    def post(self, endpoint, payload, idempotency_key):
        self.post_called = True
        return {"message": "Mock request accepted"}


class TestNDRWorkflowIntegration(unittest.TestCase):

    def test_no_reply_does_not_execute(self):
        with patch(
            "src.services.ndr_workflow.decide_action",
            return_value={"action": "no_reply"}
        ):
            result = process_ndr([], "CUSTOMER_NOT_REACHABLE")

        self.assertEqual(result["status"], "no_action")

    def test_stop_blocks_execution(self):
        client = MockTMSClient()

        with patch(
            "src.services.ndr_workflow.decide_action",
            return_value={"action": "opt_out"}
        ):
            result = process_ndr(
                ["STOP"],
                "CUSTOMER_NOT_REACHABLE",
                tms_client=client,
                awb="TEST123",
                idempotency_key="key-1"
            )

        self.assertEqual(result["status"], "blocked_opt_out")
        self.assertFalse(client.get_called)
        self.assertFalse(client.post_called)

    def test_invalid_address_is_rejected(self):
        details = {
            "line1": "Flat 12, MG Road",
            "landmark": "Near City Mall",
            "pincode": "41100"
        }

        with patch(
            "src.services.ndr_workflow.decide_action",
            return_value={"action": "address_update"}
        ):
            result = process_ndr(
                ["Please correct my address"],
                "ADDRESS_ISSUE",
                details=details
            )

        self.assertEqual(result["status"], "invalid_pincode")
        self.assertFalse(result["validation"]["valid"])

    def test_prepaid_requires_consent(self):
        client = MockTMSClient()

        with patch(
            "src.services.ndr_workflow.decide_action",
            return_value={"action": "prepaid"}
        ):
            result = process_ndr(
                ["I want to pay online"],
                "COD_NOT_READY",
                tms_client=client,
                awb="TEST123",
                idempotency_key="key-2",
                customer_consented=False
            )

        self.assertEqual(
            result["status"],
            "consent_required"
        )
        self.assertFalse(client.post_called)

    def test_rto_requires_refusal_confirmation(self):
        client = MockTMSClient()

        with patch(
            "src.services.ndr_workflow.decide_action",
            return_value={"action": "rto"}
        ):
            result = process_ndr(
                ["I refuse delivery"],
                "CUSTOMER_REFUSED",
                tms_client=client,
                awb="TEST123",
                idempotency_key="key-3",
                customer_refused=False
            )

        self.assertEqual(
            result["status"],
            "customer_confirmation_required"
        )
        self.assertFalse(client.post_called)

    def test_prepaid_executes_after_consent(self):
        client = MockTMSClient()

        with patch(
            "src.services.ndr_workflow.decide_action",
            return_value={"action": "prepaid"}
        ):
            result = process_ndr(
                ["I agree to pay online"],
                "COD_NOT_READY",
                tms_client=client,
                awb="TEST123",
                idempotency_key="key-4",
                customer_consented=True
            )

        self.assertEqual(
            result["status"],
            "prepaid_conversion_submitted"
        )
        self.assertTrue(client.post_called)


if __name__ == "__main__":
    unittest.main()
