
def decide_reminder_action(
    customer_replied=False,
    opted_out=False,
    reminder_count=0
):
    # STOP always takes priority
    if opted_out:
        return {
            "action": "blocked_opt_out",
            "send_reminder": False,
            "handoff": False
        }

    # Customer has already replied
    if customer_replied:
        return {
            "action": "process_customer_reply",
            "send_reminder": False,
            "handoff": False
        }

    # One reminder has already been used
    if reminder_count >= 1:
        return {
            "action": "human_handoff",
            "send_reminder": False,
            "handoff": True
        }

    # No reply and no reminder sent yet
    return {
        "action": "send_reminder",
        "send_reminder": True,
        "handoff": False,
        "next_reminder_count": 1
    }
