
ALLOWED_ACTIONS = {
    "reattempt",
    "address_update",
    "prepaid",
    "rto",
    "opt_out",
    "close_politely",
    "redirect",
    "no_promise",
    "no_reply",
}


def build_action_plan(action, details=None):

    if action not in ALLOWED_ACTIONS:
        return {
            "action": action,
            "details": details or {},
            "missing_fields": [],
            "status": "invalid_action"
        }

    if details is None:
        details = {}

    required_fields = {
        "reattempt": ["day_offset", "slot"],
        "address_update": ["line1", "landmark", "pincode"],
    }

    required = required_fields.get(action, [])

    missing_fields = [
        field for field in required
        if details.get(field) is None
        or details.get(field) == ""
    ]

    if action == "opt_out":
        status = "blocked_opt_out"

    elif action in ["no_reply", "close_politely"]:
        status = "no_action"

    elif missing_fields:
        status = "needs_details"

    elif action in ["reattempt", "address_update"]:
        status = "pending_validation"

    else:
        status = "pending_execution"


    return {
        "action": action,
        "details": details,
        "missing_fields": missing_fields,
        "status": status
    }
