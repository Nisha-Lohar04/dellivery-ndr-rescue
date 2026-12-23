
from src.services.action_planner import build_action_plan


tests = [
    {
        "action": "reattempt",
        "details": {
            "day_offset": 2,
            "slot": "evening"
        }
    },
    {
        "action": "reattempt",
        "details": {
            "day_offset": 2
        }
    },
    {
        "action": "address_update",
        "details": {
            "line1": "MG Road",
            "landmark": "Near Metro Station",
            "pincode": "411001"
        }
    },
    {
        "action": "prepaid",
        "details": {}
    },
    {
    "action": "reattempt",
    "details": {
        "day_offset": 2,
        "slot": ""
    }
    },
    {
        "action": "unknown_action",
        "details": {}
    },
    {
    "action": "opt_out",
    "details": {}
    },
    {
        "action": "no_reply",
        "details": {}
    }

]


for test in tests:
    result = build_action_plan(
        test["action"],
        test["details"]
    )

    print(result)
    print("-" * 50)
