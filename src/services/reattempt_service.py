
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo


ALLOWED_SLOTS = {
    "morning",
    "afternoon",
    "evening"
}


def validate_reattempt(date_string, slot, today=None):

    if today is None:
        today = datetime.now(
            ZoneInfo("Asia/Kolkata")
        ).date()

    try:
        reattempt_date = date.fromisoformat(date_string)
    except ValueError:
        return {
            "valid": False,
            "reason": "Invalid date format. Use YYYY-MM-DD."
        }

    if reattempt_date < today:
        return {
            "valid": False,
            "reason": "Reattempt date cannot be in the past."
        }

    if reattempt_date > today + timedelta(days=3):
        return {
            "valid": False,
            "reason": "Reattempt date cannot be more than 3 days ahead."
        }

    if reattempt_date.weekday() == 6:
        return {
            "valid": False,
            "reason": "Sunday reattempts are not allowed."
        }

    if slot not in ALLOWED_SLOTS:
        return {
            "valid": False,
            "reason": "Invalid delivery slot."
        }

    return {
        "valid": True,
        "date": date_string,
        "slot": slot
    }



def schedule_reattempt(
    awb,
    date_string,
    slot,
    tms_client,
    idempotency_key,
    note="Customer requested reattempt",
    today=None
):
    # 1. Validate date and slot
    validation = validate_reattempt(
        date_string,
        slot,
        today=today
    )

    if not validation["valid"]:
        return {
            "success": False,
            "status": "validation_failed",
            "reason": validation["reason"]
        }

    # 2. Fetch current shipment information
    shipment = tms_client.get_shipment(awb)

    # 3. Check shipment status
    if shipment.get("status") != "NDR":
        return {
            "success": False,
            "status": "ineligible_status"
        }

    # 4. Never process opted-out shipments
    if shipment.get("opted_out"):
        return {
            "success": False,
            "status": "blocked_opt_out"
        }

    # 5. Prevent duplicate scheduling
    if shipment.get("next_attempt"):
        return {
            "success": False,
            "status": "already_scheduled"
        }

    # 6. Send the request to TMS
    response = tms_client.post(
        f"/v1/shipments/{awb}/reattempt",
        payload={
            "date": date_string,
            "slot": slot,
            "note": note
        },
        idempotency_key=idempotency_key
    )

    return {
        "success": True,
        "status": "reattempt_submitted",
        "response": response
    }
