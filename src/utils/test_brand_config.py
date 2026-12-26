
import unittest

from src.config.brand_config import get_brand_config
from src.services.ndr_workflow import process_ndr


class TestBrandConfig(unittest.TestCase):

    def test_default_brand_config(self):
        config = get_brand_config()

        self.assertEqual(config["brand_name"], "Dellivery")
        self.assertIn("reattempt", config["allowed_actions"])

    def test_custom_brand_config(self):
        config = get_brand_config({
            "brand_name": "TestBrand",
            "allowed_actions": ["reattempt"],
        })

        self.assertEqual(config["brand_name"], "TestBrand")
        self.assertEqual(config["allowed_actions"], ["reattempt"])

    def test_unsupported_action_rejected(self):
        with self.assertRaises(ValueError):
            get_brand_config({
                "allowed_actions": ["refund"],
            })

    def test_disabled_action_does_not_execute(self):
        result = process_ndr(
            customer_turns=["Please deliver tomorrow"],
            reason_code="CUSTOMER_NOT_REACHABLE",
            details={"day_offset": 1, "slot": "morning"},
            brand_config={
                "allowed_actions": ["address_update"],
            },
        )

        self.assertEqual(result["status"], "brand_action_disabled")


    def test_friendly_tone_changes_reply(self):
        from src.api.main import localized_reply

        reply = localized_reply(
            "en", "scheduled", {"tone": "friendly"}
        )
        self.assertIn("We're here to help!", reply)

    def test_professional_tone_changes_reply(self):
        from src.api.main import localized_reply

        reply = localized_reply(
            "en", "scheduled", {"tone": "professional"}
        )
        self.assertTrue(reply.startswith("Dear customer,"))

    def test_concise_tone_changes_reply(self):
        from src.api.main import localized_reply

        reply = localized_reply(
            "en", "scheduled", {"tone": "concise"}
        )
        self.assertEqual(reply, "Delivery reattempt scheduled. Thank you.")


    def test_address_update_replies_support_all_languages_and_tones(self):
        from src.api.main import localized_reply

        languages = ["en", "hi", "hinglish", "ta"]
        tones = ["friendly", "professional", "concise"]
        reply_kinds = [
            "serviceability_unavailable",
            "not_serviceable",
            "invalid_pincode",
            "need_address",
        ]

        for language in languages:
            for tone in tones:
                for kind in reply_kinds:
                    with self.subTest(
                        language=language,
                        tone=tone,
                        kind=kind
                    ):
                        reply = localized_reply(
                            language,
                            kind,
                            {"tone": tone}
                        )

                        self.assertIsInstance(reply, str)
                        self.assertTrue(reply.strip())


if __name__ == "__main__":
    unittest.main()
