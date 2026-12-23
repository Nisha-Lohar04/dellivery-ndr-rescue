def execute_rto(
    awb,
    tms_client,
    idempotency_key,
    customer_refused=False
):
    # 1. Require customer refusal confirmation
    if not customer_refused:
        return {
            "success": False,
            "status": "customer_confirmation_required"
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

    # 5. Submit RTO request
    response = tms_client.post(
        f"/v1/shipments/{awb}/rto",
        payload={"reason": "Customer refused delivery"},
        idempotency_key=idempotency_key
    )

    return {
        "success": True,
        "status": "rto_submitted",
        "response": response
    }