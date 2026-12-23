def convert_to_prepaid(
    awb,
    tms_client,
    idempotency_key,
    customer_consented=False
):
    # 1. Require explicit customer consent
    if not customer_consented:
        return {
            "success": False,
            "status": "consent_required"
        }

    # 2. Fetch shipment details
    shipment = tms_client.get_shipment(awb)

    # 3. Check shipment status
    if shipment.get("status") != "NDR":
        return {
            "success": False,
            "status": "ineligible_status"
        }

    # 4. Check opt-out
    if shipment.get("opted_out"):
        return {
            "success": False,
            "status": "blocked_opt_out"
        }

    # 5. Avoid switching an already prepaid shipment
    if shipment.get("payment_mode") == "prepaid":
        return {
            "success": True,
            "status": "already_prepaid"
        }

    # 6. Only convert COD shipments
    if shipment.get("payment_mode") != "COD":
        return {
            "success": False,
            "status": "unsupported_payment_mode"
        }

    # 7. Submit prepaid conversion to TMS
    response = tms_client.post(
        f"/v1/shipments/{awb}/payment-mode",
        payload={"mode": "prepaid"},
        idempotency_key=idempotency_key
    )

    return {
        "success": True,
        "status": "prepaid_conversion_submitted",
        "response": response
    }