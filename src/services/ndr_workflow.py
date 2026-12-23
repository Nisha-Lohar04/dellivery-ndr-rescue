from src.agents.rule_engine import decide_action
from src.services.action_planner import build_action_plan
from src.services.address_validator import validate_address

def process_ndr(customer_turns, reason_code, details=None, must_reject_pincode=None, tms_client=None):

    # Step 1: Identify the required action
    decision = decide_action(customer_turns, reason_code)
    action = decision["action"]

    # STOP must block all further processing
    if action == "opt_out":
        return {
            "action": "opt_out",
            "details": {},
            "missing_fields": [],
            "status": "blocked_opt_out"
        }

    # Step 2: Create an action plan
    plan = build_action_plan(action, details)

    # Step 3: Validate address if address update is required
    if action == "address_update" and plan["status"] != "needs_details":
        validation = validate_address(
        details,
        must_reject_pincode,
        tms_client=tms_client
    )

        if not validation["valid"]:
            plan["status"] = validation["status"]
            plan["validation"] = validation
        else:
            plan["validation"] = validation

    return plan