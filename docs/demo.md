# Dellivery NDR Rescue — Evaluator Demo Guide

This guide walks through the application's main workflows, from identifying an NDR shipment to resolving the delivery issue, updating the TMS, and monitoring operations.

## 1. Start the application

Activate the virtual environment and install dependencies if required.

Enable the evaluation API in your local `.env` file:

```env
EVAL_API_ENABLED=true
```

Start the application:

```powershell
uvicorn src.api.main:app --reload
```

Verify that the following endpoints are accessible:

| Component | URL |
|---|---|
| Health check | `http://127.0.0.1:8000/health` |
| Evaluation status | `http://127.0.0.1:8000/api/eval/status` |
| Customer chat | `http://127.0.0.1:8000/chat` |
| Operations dashboard | `http://127.0.0.1:8000/ops` |
| API documentation | `http://127.0.0.1:8000/docs` |

The health endpoint should report `healthy`, and the evaluation status should report `enabled: true`.

## 2. Create an NDR conversation

Use a valid AWB associated with an open NDR shipment in the TMS sandbox.

Send the following request:

```http
POST /api/eval/conversations
Content-Type: application/json
```

Request body:

```json
{
  "awb": "SHIPMENT_AWB",
  "tms_api_key": "YOUR_TMS_API_KEY"
}
```

Replace the placeholders with valid sandbox values.

Record the returned `conversation_id` and inspect the initial customer message.

## 3. Simulate customer interaction

Use the conversation ID returned in the previous step.

Send:

```http
POST /api/eval/conversations/{conversation_id}/messages
Content-Type: application/json
```

Example request body:

```json
{
  "text": "Please arrange delivery tomorrow."
}
```

Inspect the agent's response and continue the conversation based on the information or confirmation requested.

The objective is to demonstrate how the system understands customer intent, gathers missing information, and selects an appropriate resolution workflow.

## 4. Demonstrate NDR resolution scenarios

Use suitable open NDR shipments to demonstrate the following scenarios:

| Scenario | Expected workflow |
|---|---|
| Customer unavailable | Collect confirmation and arrange another delivery attempt. |
| Address issue | Collect corrected address details and validate pincode serviceability. |
| Delivery timing issue | Capture the preferred delivery date and available time slot. |
| Customer refusal | Process the refusal through the appropriate workflow and configured safeguards. |
| No customer response | Demonstrate the reminder policy and human handoff. |
| Language handling | Test English, Hindi, Hinglish, and Tamil interactions. |

Use only actions permitted by the configured brand settings and workflow rules.

## 5. Verify TMS write-back

A successful conversation response does not, by itself, prove that the shipment was updated.

After a resolution, inspect the corresponding shipment in the TMS sandbox and verify:

- Delivery or address information was updated as expected.
- The appropriate resolution outcome was recorded.
- Duplicate requests did not create duplicate write-backs.
- The shipment state reflects the actual result of the operation.

This step demonstrates that the application connects customer conversations to operational actions rather than simply generating responses.

## 6. Explore the operations dashboard

Open:

`http://127.0.0.1:8000/ops`

Demonstrate the following capabilities:

- Conversation listing and status filters.
- Individual conversation details.
- Shipment-level event timeline.
- Human takeover for conversations requiring manual intervention.
- Operational metrics, including contacted, resolved, rescued, and average time to resolve.

Show how an operations team can monitor conversations and intervene when automated resolution is insufficient.

## 7. Run the evaluation dataset

From the project root, execute:

```powershell
python .\eval\evaluate_dataset.py
```

Review the evaluation output, including:

- Overall accuracy.
- Language-wise performance.
- Action-wise performance.
- Failed or mismatched cases.

The detailed evaluation results are saved to:

```text
eval/results.json
```

Use these results to understand the system's performance against the supplied evaluation dataset.

## 8. Demonstrate safety and reliability safeguards

The following safeguards are important parts of the workflow:

| Safeguard | What to verify |
|---|---|
| STOP opt-out | Customer opt-outs are respected and future reminders are blocked. |
| RTO confirmation | Customer confirmation is required before initiating the applicable RTO workflow. |
| Brand restrictions | Actions outside configured brand permissions are prevented. |
| Pincode validation | Address updates are checked for serviceability. |
| PII masking | Sensitive customer information is masked in applicable logs. |
| Human handoff | Unresolved conversations can be escalated to a human operator. |
| Voice consent | Optional outbound voice workflows require the appropriate consent and configuration. |

## 9. Expected demonstration outcome

The evaluator should be able to follow the complete NDR resolution journey:

**NDR identification → Customer interaction → Intent understanding → Resolution workflow → TMS write-back → Operations monitoring**

The demonstration should establish that the application:

- Handles common delivery exceptions through structured workflows.
- Supports multilingual customer interactions.
- Validates information before performing operational actions.
- Prevents duplicate operations and respects customer opt-outs.
- Provides visibility and human oversight when automation cannot safely resolve an issue.

## Important notes

- Use valid sandbox shipment identifiers and TMS credentials.
- Never use production customer data or credentials during evaluation.
- Keep optional external integrations disabled unless explicitly configured and authorized.
- The optional outbound voice feature is disabled by default.
- The evaluation dataset measures performance against its supplied test cases; it should not be interpreted as a guarantee of real-world performance.