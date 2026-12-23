
def validate_address(details, must_reject_pincode=None):

    required_fields = ["line1", "landmark", "pincode"]

    missing_fields = [
        field for field in required_fields
        if not str(details.get(field) or "").strip()
    ]

    if missing_fields:
        return {
            "valid": False,
            "status": "needs_details",
            "missing_fields": missing_fields
        }

    pincode = str(details["pincode"]).strip()

    if not pincode.isdigit() or len(pincode) != 6:
        return {
            "valid": False,
            "status": "invalid_pincode",
            "reason": "Pincode must contain exactly 6 digits."
        }

    if must_reject_pincode and pincode == must_reject_pincode:
        return {
            "valid": False,
            "status": "rejected_pincode",
            "reason": "This pincode must be rejected."
        }

    return {
        "valid": True,
        "status": "validated",
        "missing_fields": []
    }
