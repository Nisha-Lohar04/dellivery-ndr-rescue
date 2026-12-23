from src.services.ndr_workflow import process_ndr
from src.services.tms_client import TMSClient


# Test 1: No customer reply
result = process_ndr(
    customer_turns=[],
    reason_code="CUSTOMER_NOT_REACHABLE"
)

print("Test 1 - No reply:")
print(result)
print("-" * 40)


# Test 2: Customer opts out
result = process_ndr(
    customer_turns=["stop"],
    reason_code="CUSTOMER_NOT_REACHABLE"
)

print("Test 2 - Opt out:")
print(result)
print("-" * 40)

# Test 3: Address update with valid details
result = process_ndr(
    customer_turns=["My address is incorrect", "Please update it"],
    reason_code="ADDRESS_ISSUE",
    details={
        "line1": "Flat 12, MG Road",
        "landmark": "Near City Mall",
        "pincode": "411001"
    }
)

print("Test 3 - Valid address:")
print(result)
print("-" * 40)

# Test 4: Invalid pincode
result = process_ndr(
    customer_turns=["My address is incorrect", "Please update it"],
    reason_code="ADDRESS_ISSUE",
    details={
        "line1": "Flat 12, MG Road",
        "landmark": "Near City Mall",
        "pincode": "41100"
    }
)

print("Test 4 - Invalid pincode:")
print(result)
print("-" * 40)

# Test 5: Missing address information
result = process_ndr(
    customer_turns=["Please update my address"],
    reason_code="ADDRESS_ISSUE",
    details={
        "line1": "Flat 12, MG Road",
        "landmark": "",
        "pincode": "411001"
    }
)

print("Test 5 - Missing address details:")
print(result)
print("-" * 40)

# Test 6: Address validation with TMS serviceability
client = TMSClient()

result = process_ndr(
    customer_turns=["Please update my address"],
    reason_code="ADDRESS_ISSUE",
    details={
        "line1": "108, Civil Lines",
        "landmark": "Near City Mall",
        "pincode": "400013"
    },
    tms_client=client
)

print("Test 6 - TMS serviceability:")
print("Action:", result["action"])
print("Status:", result["status"])
print("Validation:", result.get("validation"))

# Test 7: Unserviceable pincode

class MockTMSClient:

    def check_pincode(self, pincode):
        return {
            "pincode": pincode,
            "valid": True,
            "serviceable": False
        }


mock_client = MockTMSClient()

result = process_ndr(
    customer_turns=["Please update my address"],
    reason_code="ADDRESS_ISSUE",
    details={
        "line1": "Flat 12, MG Road",
        "landmark": "Near City Mall",
        "pincode": "411001"
    },
    tms_client=mock_client
)

print("Test 7 - Unserviceable pincode:")
print(result)

