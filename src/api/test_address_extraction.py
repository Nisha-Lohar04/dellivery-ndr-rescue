import unittest

from src.api.main import extract_address_details


class TestAddressExtraction(unittest.TestCase):

    def test_extracts_all_address_fields(self):
        message = (
            "Address: Flat 202, ABC Apartments, MG Road; "
            "Landmark: Near City Mall; "
            "City: Pune; "
            "Pincode: 411001"
        )

        result = extract_address_details(message)

        self.assertEqual(result["line1"], "Flat 202, ABC Apartments, MG Road")
        self.assertEqual(result["landmark"], "Near City Mall")
        self.assertEqual(result["city"], "Pune")
        self.assertEqual(result["pincode"], "411001")

    def test_preserves_existing_details(self):
        existing = {"city": "Mumbai", "language": "en"}

        result = extract_address_details(
            "Address: 10 MG Road; Landmark: Near Station",
            existing
        )

        self.assertEqual(result["city"], "Mumbai")
        self.assertEqual(result["language"], "en")
        self.assertEqual(result["line1"], "10 MG Road")
        self.assertEqual(result["landmark"], "Near Station")

    def test_ignores_unknown_fields(self):
        result = extract_address_details(
            "Name: Rahul; Address: 10 MG Road"
        )

        self.assertNotIn("name", result)
        self.assertEqual(result["line1"], "10 MG Road")


if __name__ == "__main__":
    unittest.main()