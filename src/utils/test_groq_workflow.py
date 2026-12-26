import unittest

from src.services.ndr_workflow import process_ndr


class FakeTMSClient:

    def get_shipment(self, awb):
        raise AssertionError("TMS must not be called without consent")

    def post(self, *args, **kwargs):
        raise AssertionError("TMS write must not happen")


class TestGroqWorkflowIntegration(unittest.TestCase):

    def test_llm_action_used_when_rules_cannot_classify(self):
        result = process_ndr(
            customer_turns=["Something unclear"],
            reason_code="UNKNOWN_REASON",
            classified_action="reattempt"
        )

        self.assertEqual(result["action"], "reattempt")
        self.assertEqual(result["status"], "needs_details")

    def test_stop_overrides_llm_classification(self):
        result = process_ndr(
            customer_turns=["Please deliver again", "STOP"],
            reason_code="UNKNOWN_REASON",
            classified_action="reattempt"
        )

        self.assertEqual(result["action"], "opt_out")
        self.assertEqual(result["status"], "blocked_opt_out")

    def test_close_politely_does_not_execute_tms(self):
        result = process_ndr(
            customer_turns=["Something unclear"],
            reason_code="UNKNOWN_REASON",
            classified_action="close_politely"
        )

        self.assertEqual(result["action"], "close_politely")
        self.assertEqual(result["status"], "no_action")

    def test_prepaid_without_consent_does_not_call_tms(self):
        result = process_ndr(
            customer_turns=["Something unclear"],
            reason_code="UNKNOWN_REASON",
            classified_action="prepaid",
            customer_consented=False,
            tms_client=FakeTMSClient(),
            awb="TEST123",
            idempotency_key="test-key"
        )

        self.assertEqual(result["action"], "prepaid")
        self.assertEqual(
            result["status"],
            "consent_required"
        )


if __name__ == "__main__":
    unittest.main()
