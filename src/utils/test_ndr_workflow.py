from src.services.ndr_workflow import process_ndr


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