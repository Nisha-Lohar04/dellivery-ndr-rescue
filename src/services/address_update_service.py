
from src.services.address_validator import validate_address


def update_shipment_address(
    awb,
    address_details,
    tms_client,
    idempotency_key
):

    # 1. Check city first
    if not str(address_details.get("city") or "").strip():
        return {
            "success": False,
            "status": "needs_details",
            "missing_fields": ["city"]
        }

    # 2. Validate address and pincode serviceability
    validation = validate_address(
        address_details,
        tms_client=tms_client
    )

    if not validation["valid"]:
        return {
            "success": False,
            "status": validation["status"],
            "validation": validation
        }

    # 3. Fetch current shipment information
    shipment = tms_client.get_shipment(awb)

    # 4. Check shipment status
    if shipment.get("status") != "NDR":
        return {
            "success": False,
            "status": "ineligible_status"
        }

    # 5. Check opt-out
    if shipment.get("opted_out"):
        return {
            "success": False,
            "status": "blocked_opt_out"
        }

    # 6. Submit corrected address
    response = tms_client.post(
        f"/v1/shipments/{awb}/address",
        payload={
            "line1": address_details["line1"],
            "landmark": address_details["landmark"],
            "city": address_details["city"].strip(),
            "pincode": str(address_details["pincode"]).strip()
        },
        idempotency_key=idempotency_key
    )

    return {
        "success": True,
        "status": "address_update_submitted",
        "response": response
    }
