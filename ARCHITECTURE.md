# Dellivery NDR Rescue — Architecture

![Dellivery NDR Rescue - System Architecture](docs/architecture.png)

## 1. Overview

Dellivery NDR Rescue is an AI-assisted delivery recovery system. It handles failed delivery notifications (NDRs), communicates with customers, and updates shipment outcomes in the Transport Management System (TMS).

## 2. High-Level Workflow

1. The evaluator or TMS provides a shipment AWB and NDR details.
2. The FastAPI application retrieves shipment information through the TMS client.
3. The conversation workflow identifies the delivery failure reason.
4. The rule engine processes the customer's response and determines the appropriate recovery action.
5. The customer receives a localized response in English, Hindi, Hinglish, or Tamil.
6. The system validates required information and performs the appropriate TMS write-back.
7. Conversation events and shipment outcomes are available for operational tracking.

## 3. Main Components

- **API layer:** FastAPI endpoints for health checks, evaluator conversations, and operations.
- **TMS client:** Communicates with the external TMS API, including retries, pagination, rate limiting, and idempotent write-backs.
- **Conversation workflow:** Manages customer interactions and delivery recovery decisions.
- **Rule engine:** Handles failure reasons, customer responses, and recovery actions.
- **Address validation:** Checks address details and pincode serviceability.
- **Storage:** Persists conversation and reminder information using SQLite.
- **Reminder workflow:** Handles follow-up reminders and optional voice-call workflows.
- **Operations interface:** Provides shipment and conversation visibility with human takeover support.

## 4. Recovery Actions

Depending on the customer's response and shipment status, the system can:
- Schedule a delivery reattempt.
- Update an incomplete or incorrect address.
- Switch an eligible COD shipment to prepaid.
- Handle redirection where supported.
- Respect opt-out requests.
- Close conversations politely when recovery is declined.

## 5. Reliability and Safety

- Retries and backoff for transient TMS failures.
- Idempotency keys to prevent duplicate write-backs.
- Pincode serviceability validation before address updates.
- PII-conscious handling of customer information.
- Customer opt-out support.
- No unsupported refund or discount promises.
- Optional outbound voice calls require consent and explicit configuration.

## 6. Evaluation

The project includes an evaluation dataset of 300 supplied conversations and automated tests covering the main workflows. The reported 300/300 result represents expected action matches on that supplied dataset, not a guarantee of real-world accuracy.

## 7. Technology Stack

- Python
- FastAPI
- SQLite
- Requests
- Pytest
- External TMS API
- Optional Twilio voice integration
