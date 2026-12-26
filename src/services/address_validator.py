from src.services.tms_client import TMSClient

def validate_address(details, must_reject_pincode=None, tms_client=None):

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

    # Check actual pincode serviceability through TMS

    # Check actual pincode serviceability through TMS
    if tms_client is not None:
        try:
            serviceability = tms_client.check_pincode(pincode)
        except Exception:
            return {
                "valid": False,
                "status": "serviceability_unavailable",
                "reason": "Pincode serviceability could not be checked. Please try again."
            }

        if not serviceability.get("valid"):
            return {
                "valid": False,
                "status": "invalid_pincode",
                "reason": "Pincode is not valid."
            }

        if not serviceability.get("serviceable"):
            return {
                "valid": False,
                "status": "not_serviceable",
                "reason": "Delivery is not available at this pincode."
            }


    return {
        "valid": True,
        "status": "validated",
        "missing_fields": [],
        "serviceability_checked": tms_client is not None
    }
