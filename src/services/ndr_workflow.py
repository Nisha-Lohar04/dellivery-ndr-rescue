
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from src.agents.rule_engine import decide_action
from src.services.action_planner import build_action_plan
from src.services.address_validator import validate_address
from src.services.address_update_service import update_shipment_address
from src.services.reattempt_service import schedule_reattempt
from src.services.prepaid_service import convert_to_prepaid
from src.services.rto_service import execute_rto
from src.services.reminder_service import decide_reminder_action
from src.services.reminder_store import ReminderStore
from src.config.brand_config import (
    get_brand_config,
    EXECUTABLE_ACTIONS,
)


def process_ndr(
    customer_turns,
    reason_code,
    details=None,
    must_reject_pincode=None,
    tms_client=None,
    awb=None,
    idempotency_key=None,
    customer_consented=False,
    customer_refused=False,
    reminder_count=0,
    conversation_id=None,
    reminder_store=None,
    brand_config=None,
    classified_action=None,
):
    # 1. Identify action
    decision = decide_action(customer_turns, reason_code)
    action = decision["action"]

    # Use the LLM result only when rules cannot classify the message.
    if action == "needs_classification" and classified_action in {
        "reattempt",
        "address_update",
        "prepaid",
        "rto",
        "no_promise",
        "redirect",
        "close_politely",
    }:
        action = classified_action

    if action == "no_reply":
        current_reminder_count = reminder_count

        if reminder_store is not None:
            if not conversation_id:
                return {
                    "action": "needs_conversation_id",
                    "details": {},
                    "missing_fields": ["conversation_id"],
                    "status": "needs_conversation_id"
                }

            current_reminder_count = (
                reminder_store.get_reminder_count(conversation_id)
            )

        reminder = decide_reminder_action(
            customer_replied=False,
            opted_out=False,
            reminder_count=current_reminder_count
        )

        return {
            "action": reminder["action"],
            "details": {},
            "missing_fields": [],
            "status": reminder["action"],
            "reminder": reminder
        }
    
    # 2. STOP blocks all execution
    if action == "opt_out":
        return {
            "action": "opt_out",
            "details": {},
            "missing_fields": [],
            "status": "blocked_opt_out"
        }

    # 3. Apply brand-level action restrictions.
    brand = get_brand_config(brand_config)

    if (
        action in EXECUTABLE_ACTIONS
        and action not in brand["allowed_actions"]
    ):
        return {
            "action": action,
            "details": details or {},
            "missing_fields": [],
            "status": "brand_action_disabled",
        }
    
    if details is None:
        details = {}

    # 3. Build action plan
    plan = build_action_plan(action, details)

    # 4. Handle address validation
    if action == "address_update":
        if plan["status"] == "needs_details":
            return plan

        # If execution context is unavailable, still validate the address.
        if not tms_client or not awb or not idempotency_key:
            validation = validate_address(
                details,
                must_reject_pincode,
                tms_client=tms_client
            )

            plan["validation"] = validation

            if not validation["valid"]:
                plan["status"] = validation["status"]
            else:
                plan["status"] = "validated"

            return plan

    # 5. Only execute valid pending actions
    if plan["status"] not in {
        "pending_validation",
        "pending_execution"
    }:
        return plan

    if tms_client is None or not awb or not idempotency_key:
        plan["status"] = "needs_execution_context"
        return plan

    # 6. Execute the selected action
    if action == "address_update":
        result = update_shipment_address(
            awb,
            details,
            tms_client,
            idempotency_key
        )

    elif action == "reattempt":
        day_offset = int(details["day_offset"])

        today = datetime.now(
            ZoneInfo("Asia/Kolkata")
        ).date()

        reattempt_date = (
            today + timedelta(days=day_offset)
        ).isoformat()

        result = schedule_reattempt(
            awb,
            reattempt_date,
            details["slot"],
            tms_client,
            idempotency_key
        )

    elif action == "prepaid":
        result = convert_to_prepaid(
            awb,
            tms_client,
            idempotency_key,
            customer_consented=customer_consented
        )

    elif action == "rto":
        result = execute_rto(
            awb,
            tms_client,
            idempotency_key,
            customer_refused=customer_refused
        )

    else:
        return plan

    # 7. Return execution result
    plan["execution"] = result
    plan["status"] = result["status"]

    return plan
