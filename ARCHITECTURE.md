# Dellivery NDR Rescue — Technical Architecture

![Dellivery NDR Rescue - System Architecture](docs/architecture.png)

## 1. System Overview

Dellivery NDR Rescue is an AI-assisted delivery recovery system that helps resolve Non-Delivery Reports (NDRs) by communicating with customers, validating their responses, and updating shipment outcomes through an external Transport Management System (TMS).

The system is designed around a practical operational problem: a failed delivery should trigger a structured recovery conversation rather than immediately becoming a return-to-origin (RTO) shipment.

### System boundaries

- **TMS:** External source of shipment and NDR information. The application retrieves shipment details and performs supported write-backs through its API.
- **Backend:** Python/FastAPI application responsible for conversation orchestration, decision-making, validation, persistence, and TMS integration.
- **Customer interface:** A WhatsApp-style web chat for customer interactions. This is a web interface, not a live WhatsApp integration.
- **Operations interface:** A dashboard for monitoring conversations, reviewing timelines, filtering cases, and taking over conversations.
- **AI classification:** Optional Groq-based classification for messages the rule engine cannot confidently classify. The rules remain the primary decision mechanism.

The current implementation starts conversations through the evaluator/API workflow and customer interface. It does not claim to implement a production TMS webhook consumer or continuous NDR polling service.

## 2. End-to-End Workflow

1. **Conversation initiation:** The evaluator or application supplies an AWB and TMS credentials.
2. **Shipment lookup:** The backend retrieves the relevant shipment and NDR information using the TMS client.
3. **Conversation setup:** The workflow establishes the conversation context and identifies the delivery failure reason.
4. **Customer interaction:** The customer receives a message through the web chat in a supported language.
5. **Intent detection:** The rule engine examines the customer's response. If it cannot classify the response, an optional LLM classification can be used.
6. **Action planning:** The action planner checks whether the proposed action is supported and whether the required information is available.
7. **Validation:** Action-specific checks run before an external update is attempted. Address changes, for example, require address details and pincode validation.
8. **TMS write-back:** The relevant service performs the supported shipment update using the TMS client.
9. **Persistence:** Conversation messages, status changes, and timeline events are recorded.
10. **Operational visibility:** The dashboard exposes conversation status, outcomes, metrics, and human takeover controls.

The workflow separates understanding a customer's message from executing a shipment action. This prevents a detected intent from automatically becoming an unchecked external update.

## 3. Application Components

### API layer — `src/api/main.py`

The FastAPI application is the entry point for the backend.

It exposes:
- Health and service-status endpoints.
- Evaluator conversation endpoints.
- Customer conversation endpoints.
- Operations endpoints.
- API documentation through FastAPI's `/docs` interface.

It also serves the customer chat and operations dashboard interfaces.

### Conversation orchestrator — `src/services/ndr_workflow.py`

`process_ndr()` coordinates the recovery decision.

Its responsibilities include:
- Calling the rule engine to identify the customer's intent.
- Using an optional classified action when the rules return `needs_classification`.
- Handling no-reply decisions.
- Blocking opt-out requests from normal action execution.
- Applying brand-level action restrictions.
- Coordinating validation and the appropriate action service.

This keeps the conversation flow separate from individual TMS operations.

### Rule engine — `src/agents/rule_engine.py`

The rule engine is the first decision-making layer.

It evaluates customer messages and the NDR reason to identify an appropriate action, such as:
- Delivery reattempt.
- Address correction.
- Prepaid conversion.
- RTO.
- Opt-out.
- Polite closure.
- No reply or unresolved classification.

The rules-first approach makes common decisions predictable and easier to test.

### Optional LLM classifier — `src/services/groq_classifier.py`

Groq-based classification is an optional fallback for messages that the rule engine cannot classify.

The workflow only accepts a classified action from an explicit allowlist. The LLM does not directly execute TMS operations.

This design keeps external actions under application control and allows the system to continue using rule-based decisions when the LLM is unavailable or not configured.

### Action planner — `src/services/action_planner.py`

The action planner prepares and validates an action before execution.

It checks supported action names and required information, helping prevent incomplete or unsupported requests from reaching the action services.

### TMS integration — `src/services/tms_client.py`

The TMS client centralizes communication with the external TMS API.

It handles:
- Authentication using a bearer token.
- Shipment and NDR retrieval.
- Pincode serviceability checks.
- Pagination.
- Request timeouts.
- Rate limiting.
- Retries and exponential backoff.
- Idempotency keys for write operations.

Centralizing these responsibilities avoids duplicating HTTP reliability logic across individual action services.

### Action services

Individual services handle specific shipment operations:

- `src/services/reattempt_service.py` — schedules a delivery reattempt.
- `src/services/address_update_service.py` — updates shipment address details.
- `src/services/prepaid_service.py` — handles eligible COD-to-prepaid conversion.
- `src/services/rto_service.py` — handles supported RTO operations.

These services separate business actions from conversation classification and orchestration.

### Address validation — `src/services/address_validator.py`

Before an address update, the validator checks that:
- `line1` is present.
- `landmark` is present.
- `pincode` is present and contains exactly six digits.
- The pincode is valid and serviceable when a TMS client is supplied.

If the TMS serviceability check fails or cannot be completed, the validator rejects the update rather than proceeding with an unverified address.

### Persistence — conversation and reminder stores

The application uses SQLite for conversation-related persistence.

The conversation store maintains conversation information, customer messages, statuses, events, and timeline data. It also supports operational metrics.

The reminder store tracks reminder state so the workflow can avoid repeatedly sending reminders.

### Data Model

The application uses SQLite for conversation state, audit events, reminder controls, voice-attempt tracking, and optional Groq usage metrics.

#### 1. Conversation database (`data/conversations.db`)

**`conversations`**

Stores the current state of each customer conversation.

| Column | Purpose |
|---|---|
| `conversation_id` | Unique conversation ID; primary key |
| `awb` | Shipment reference |
| `reason_code` | Non-delivery reason |
| `language` | Customer's preferred language |
| `customer_name` | Customer name, when available |
| `customer_turns` | JSON-serialized customer conversation turns |
| `details` | JSON-serialized conversation details |
| `status` | Conversation status; defaults to `active` |

**`conversation_events`**

Stores the conversation's audit timeline.

| Column | Purpose |
|---|---|
| `event_id` | Auto-incrementing primary key |
| `conversation_id` | Associated conversation ID |
| `awb` | Shipment reference |
| `event_type` | Type of event recorded |
| `message` | Event message; defaults to an empty string |
| `metadata` | JSON metadata; defaults to `{}` |
| `created_at` | Event timestamp in UTC |

An index on `(awb, created_at)` supports shipment-based chronological event lookups. The application associates events with conversations using `conversation_id`; the current schema does not declare a database-level foreign key.

#### 2. Reminder database (`data/reminders.db`)

**`reminder_tracking`**

Tracks whether a reminder has already been sent for a conversation.

| Column | Purpose |
|---|---|
| `conversation_key` | SHA-256 hash of the conversation ID; primary key |
| `reminder_count` | Reminder count, restricted to `0` or `1` |

**`voice_call_tracking`**

Tracks whether a voice-call attempt has been recorded.

| Column | Purpose |
|---|---|
| `conversation_key` | SHA-256 hash of the conversation ID; primary key |
| `attempted` | Attempt flag, restricted to `0` or `1` |

Both tables use hashed conversation identifiers rather than storing the original conversation ID.

#### 3. Groq usage database (`data/groq_usage.db` by default)

**`groq_usage`**

Stores token usage returned by the optional Groq classification integration.

| Column | Purpose |
|---|---|
| `id` | Auto-incrementing primary key |
| `model` | Model identifier |
| `prompt_tokens` | Input token count |
| `completion_tokens` | Output token count |
| `total_tokens` | Combined token count |
| `recorded_at` | Record timestamp; defaults to the database's current timestamp |

The database location can be overridden using `GROQ_USAGE_DB`. Usage records are written only when valid token counts are returned by Groq.

#### Storage relationships and design notes

- A conversation can have multiple associated audit events.
- Reminder and voice-attempt records use a hashed conversation identifier as their lookup key.
- Groq token usage is stored separately from conversation and reminder state.
- JSON serialization is used for flexible conversation fields and event metadata.
- SQLite keeps the prototype lightweight, but the current Render free-tier deployment does not guarantee persistent storage across restarts or redeployments.

### Customer and operations interfaces

- `src/api/customer_chat.html` — customer-facing web chat.
- `src/api/dashboard.html` — operations dashboard.

The dashboard supports conversation filtering, conversation review, timeline visibility, metrics, and human takeover.

## 4. Conversation Decision and Action Execution

The workflow follows a controlled decision sequence:

**Customer message → Intent detection → Action restrictions → Required-field validation → Action execution → TMS result → Conversation update**

The distinction between classification and execution is important.

For example, detecting that a customer wants a delivery reattempt does not itself schedule the reattempt. The workflow must first establish that the action is allowed and that the necessary information is available.

The same principle applies to address updates and other shipment operations.

### Brand-level controls

`src/config/brand_config.py` defines the default brand configuration:

- Brand name.
- Communication tone.
- Supported languages.
- Allowed executable actions.

The supported languages are English, Hindi, Hinglish, and Tamil.

The default tone is friendly. Supported tone values are friendly, professional, and concise.

Configuration validation rejects unsupported tones, languages, and actions. Refunds are not included in the executable action set.

This provides a basic foundation for adapting the workflow to different delivery brands without changing the core orchestration logic.

## 5. TMS Reliability and Idempotency

External APIs can fail temporarily, respond slowly, or return an error even when an operation has already succeeded. The TMS client therefore includes several reliability mechanisms.

### Rate limiting

The client applies a limit of 30 requests per 60-second window, using a shared request-tracking structure and lock.

### Timeouts and retries

Requests use a 15-second timeout.

The client retries transient network errors, HTTP 429 responses, and server errors (HTTP 5xx), with up to three retries and exponential backoff. It also respects the `Retry-After` response header when provided.

### Idempotent write-backs

POST operations require an idempotency key. The same key is reused across retries of the operation.

This is important when the TMS successfully processes a request but the response is lost. Retrying with the same key helps prevent the same shipment action from being applied twice, subject to the TMS API's idempotency implementation.

### Pagination

NDR retrieval supports paginated responses. The client tracks visited pages to guard against repeatedly processing the same page.

These mechanisms improve resilience when communicating with an external system that may experience rate limits, transient failures, and uncertain write outcomes.

## 6. Address Validation and Customer Safety

Address updates are particularly sensitive because an incorrect change can cause another failed delivery.

The application therefore checks required fields and pincode validity before attempting an update. Where a TMS client is available, it also checks serviceability.

If the pincode is invalid, unserviceable, or its serviceability cannot be verified, the update is rejected.

Other safety controls include:
- STOP requests are treated as opt-outs.
- Opted-out conversations are blocked from normal follow-up actions.
- Unsupported refund or discount promises are not made.
- Brand-level restrictions limit which actions can execute.
- Human takeover is available when automated recovery cannot safely continue.

### PII handling

Customer information is masked before it is passed to the optional LLM classification path. The implementation includes masking for email addresses, Indian phone numbers, six-digit pincodes, and AWB-like references.

This is a privacy safeguard, not a guarantee that every possible form of personal information is detected. Production deployment should include broader PII testing and monitoring.

## 7. Reminder and Human Handoff Workflow

The reminder decision logic is implemented in `src/services/reminder_service.py`.

It follows three main rules:

1. If the customer has opted out, reminders and automated follow-ups are blocked.
2. If the customer has already replied, the workflow processes that response instead of sending a reminder.
3. If there has been no reply and no reminder has been used, one reminder may be sent. If the customer still does not respond after the reminder, the workflow moves to human handoff.

The decision logic is designed to prevent repeated reminders and to give unresolved cases an operational escalation path.

The reminder workflow also supports an optional outbound voice-call path through `src/services/voice_service.py`. It requires explicit customer consent, the necessary contact information, enabled configuration, and a one-call guard.

Voice calling is disabled in the current deployment. Automated voice-call behavior has been tested with mocks, not through real outbound calls.

## 8. APIs and Operations

### Evaluator API

The evaluator endpoints support starting and continuing customer conversations:

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/eval/conversations` | Start a conversation using an AWB and TMS credentials |
| POST | `/api/eval/conversations/{id}/messages` | Submit a customer message and process the response |

### Operations API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/ops/conversations` | List conversations with status filtering |
| GET | `/api/ops/conversations/{conversation_id}` | Retrieve conversation details |
| GET | `/api/ops/metrics` | Retrieve operational metrics |
| POST | `/api/ops/conversations/{conversation_id}/takeover` | Initiate human takeover |

### Other endpoints

| Endpoint | Purpose |
|---|---|
| `/health` | Health check |
| `/api/eval/status` | Evaluator availability and status |
| `/docs` | Interactive API documentation |
| `/chat` | Customer chat interface |
| `/ops` | Operations dashboard |

## 9. Persistence and Operational Metrics

The conversation store maintains the information needed to understand what happened during a recovery attempt.

At a logical level, this includes:
- Conversation identity and status.
- Customer and system messages.
- Conversation events and shipment timeline.
- Reminder state.
- Resolution outcomes.

The operations dashboard uses this information to display:
- Number of customers contacted.
- Number of resolved conversations.
- Number of rescued shipments.
- Rescue rate.
- Average time to resolve.

LLM token and estimated cost metrics are available when LLM usage is configured. These estimates should not be interpreted as the total operating cost of the system because they do not necessarily include infrastructure, messaging, or other service costs.

## 10. Evaluation and Verification

The project includes an automated evaluation harness using 300 supplied conversations.

**Evaluation result: 300/300 expected action matches on the supplied dataset.**

This measures agreement with the expected actions in that dataset. It does not establish 100% real-world accuracy or guarantee performance on unseen customer messages.

The automated test suite reports:
- 92 passing tests.
- 48 passing subtests.

Additional end-to-end checks included:
- A Tamil-language delivery reattempt that successfully updated the TMS shipment status and timeline.
- A pincode serviceability rejection that prevented an address update and left the original shipment address unchanged.

Real outbound voice calls have not been tested; voice behavior is covered by mock tests.

## 11. Deployment and Current Limitations

The application is deployed on Render and uses SQLite for persistence.

The current deployment is suitable for demonstration and evaluation, but it has limitations that matter before a production rollout:

- The Render Free service can spin down when inactive.
- Its filesystem is not persistent across service restarts or redeployments, so SQLite data should not be treated as durable production storage.
- The customer interface is a web chat, not a connected WhatsApp messaging channel.
- Groq classification is optional and is not configured in the current Render deployment.
- Outbound voice calling is disabled.
- A production event-consumption mechanism for continuous TMS webhook or polling ingestion is not part of the current implementation.

### Production evolution

A production rollout would require:
- A durable managed database.
- A background job queue for reminders and asynchronous recovery workflows.
- A real customer messaging provider integration.
- A production-grade TMS event ingestion mechanism.
- Centralized logs, monitoring, alerting, and operational tracing.
- Managed secrets and deployment configuration.
- Load, concurrency, and failure-recovery testing.

These are deliberate boundaries of the current project rather than capabilities being claimed as already implemented.

## 12. Key Engineering Decisions

| Decision | Reason |
|---|---|
| Rules-first classification | Keeps common recovery decisions predictable and testable |
| Optional LLM fallback | Adds flexibility for ambiguous messages without making the LLM responsible for executing actions |
| Separate action services | Isolates shipment operations and makes individual workflows easier to test |
| Centralized TMS client | Keeps retries, rate limits, authentication, pagination, and idempotency consistent |
| Pincode validation before address updates | Prevents updates to invalid or unserviceable destinations |
| SQLite conversation persistence | Provides a lightweight persistence layer for the prototype |
| Reminder limit and human handoff | Avoids repeated automated follow-ups and provides an escalation path |
| Brand-level configuration | Allows supported languages, tone, and executable actions to be changed without rewriting the workflow |

## 13. Technology Stack

- **Language:** Python
- **Backend:** FastAPI
- **Decision engine:** Python rule-based classification
- **Optional AI:** Groq LLM classification
- **External integration:** TMS REST API
- **Persistence:** SQLite
- **HTTP client:** Requests
- **Frontend:** HTML, CSS, JavaScript
- **Testing:** Pytest
- **Optional voice integration:** Twilio
- **Deployment:** Render