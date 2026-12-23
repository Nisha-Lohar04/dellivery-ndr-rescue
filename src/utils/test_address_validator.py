
from src.services.address_validator import validate_address


tests = [
    {
        "name": "Valid address",
        "details": {
            "line1": "MG Road",
            "landmark": "Near Metro Station",
            "pincode": "411021"
        }
    },
    {
        "name": "Invalid five-digit pincode",
        "details": {
            "line1": "MG Road",
            "landmark": "Near Metro Station",
            "pincode": "41102"
        }
    },
    {
        "name": "Missing landmark",
        "details": {
            "line1": "MG Road",
            "pincode": "411021"
        }
    },
    {
        "name": "Non-numeric pincode",
        "details": {
            "line1": "MG Road",
            "landmark": "Near Metro Station",
            "pincode": "ABC123"
        }
    },
    {
        "name": "Rejected pincode",
        "details": {
            "line1": "MG Road",
            "landmark": "Near Metro Station",
            "pincode": "411021"
        },
        "must_reject_pincode": "411021"
    }
]


for test in tests:
    result = validate_address(
        test["details"],
        test.get("must_reject_pincode")
    )

    print(test["name"])
    print(result)
    print("-" * 50)
