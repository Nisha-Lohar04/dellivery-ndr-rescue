
from src.services.reattempt_service import validate_reattempt


test_cases = [
    ("2026-12-24", "evening"),  # Valid date
    ("2026-12-20", "morning"),  # Past date
    ("2026-12-27", "morning"),  # Sunday
    ("2026-12-28", "evening"),  # Beyond 3 days
    ("2026-12-24", "night"),    # Invalid slot
    ("invalid-date", "morning") # Invalid date format
]


for date_string, slot in test_cases:

    result = validate_reattempt(date_string, slot)

    print({
        "date": date_string,
        "slot": slot,
        "result": result
    })
    print("-" * 50)
