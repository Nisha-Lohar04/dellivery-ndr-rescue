# Dellivery NDR Rescue

**A multilingual, AI-assisted delivery recovery system that helps reduce avoidable Return to Origin (RTO) shipments.**

[Live Application](https://dellivery-ndr-rescue-liln.onrender.com/) · [Operations Dashboard](https://dellivery-ndr-rescue-liln.onrender.com/ops) · [API Documentation](https://dellivery-ndr-rescue-liln.onrender.com/docs) · [GitHub Repository](https://github.com/Nisha-Lohar04/dellivery-ndr-rescue)

---

## 1. The Problem

When a delivery attempt fails, the shipment becomes a Non-Delivery Report (NDR).

Common reasons include:
- The customer was unavailable.
- The delivery address was incorrect or incomplete.
- The customer requested delivery at another time.
- The customer refused the shipment.

Dellivery serves approximately 2,000 D2C brands. According to the project brief, around 18% of cash-on-delivery orders fail on the first attempt, and each Return to Origin (RTO) costs a brand approximately ₹150–₹200.

Operations teams currently contact customers manually to understand the problem and coordinate another delivery attempt.

This process is time-consuming and can result in avoidable returns.

## 2. The Solution

Dellivery NDR Rescue automates appropriate parts of this recovery process through a multilingual customer conversation and a connection to the Transport Management System (TMS).

When a delivery fails, the system:

1. Retrieves the shipment and NDR information from the TMS.
2. Starts a customer conversation through a WhatsApp-style web chat.
3. Understands the customer's response and identifies an appropriate recovery action.
4. Collects the required information and customer confirmation.
5. Validates the action against business rules and brand permissions.
6. Attempts the corresponding TMS update.
7. Records the outcome and events for operational visibility.

In the current prototype, a conversation is initiated through the evaluator API using a shipment AWB and TMS credentials. This retrieves the corresponding NDR and starts the recovery workflow. Automatic production event ingestion through a TMS webhook or polling scheduler is outside the current implementation.

An operations dashboard allows staff to monitor conversations, inspect shipment timelines and take over cases that need human attention.

**Supported conversation languages:** English, Hindi, Hinglish and Tamil.

## 3. Key Features

### Customer conversation and recovery
- Reason-specific NDR handling.
- Multilingual customer communication.
- Delivery reattempt scheduling with date and time-slot collection.
- Corrected address and landmark collection.
- Pincode validation and serviceability checks.
- Prepaid conversion where permitted and explicitly confirmed.
- Customer refusal and polite conversation closure.
- One reminder for eligible conversations with no customer response.

### TMS integration
- Shipment and NDR retrieval.
- Retry and exponential backoff for transient failures.
- Rate limiting and paginated retrieval.
- Idempotency protection for write operations.
- Shipment-level event tracking.

### Operations dashboard
- Conversation listing and status filters.
- Individual conversation details.
- Shipment event timeline.
- Human takeover.
- Contacted, resolved, rescued and rescue-rate metrics.
- Average time to resolve.

### Safety and configuration
- PII masking before LLM prompts and in stored conversation logs.
- Brand-level tone, language and action restrictions.
- Customer STOP opt-out handling.
- No unsupported refund or discount promises.
- Customer confirmation before sensitive recovery actions.

### Additional capabilities
- Optional Groq-based intent classification.
- Optional outbound voice workflow with consent checks; disabled by default and not verified through a live call.
- Evaluation harness for the supplied 300-conversation dataset.

### Feature Implementation Status

| Feature | Status |
|---|---|
| Multilingual customer web chat | Implemented |
| Rule-based intent classification | Implemented |
| TMS shipment retrieval and write-back | Implemented against mock TMS |
| Address and pincode validation | Implemented |
| Operations dashboard and human takeover | Implemented |
| Reminder limit and opt-out handling | Implemented |
| Groq intent classification | Optional; not configured in deployed version |
| Groq token usage tracking | Implemented when Groq returns valid usage data |
| Twilio outbound voice workflow | Optional; disabled and mock-tested only |
| Production WhatsApp integration | Not implemented |
| Continuous TMS webhook/polling ingestion | Not implemented |
| Durable production database | Not implemented; SQLite is used |

## 4. System Architecture

The following diagram illustrates how a failed delivery moves through
the NDR Rescue system, from evaluator/API-triggered conversation initiation to customer resolution and operational tracking.

![Dellivery NDR Rescue System Architecture](docs/architecture.png)

### End-to-end flow

1. The evaluator or application supplies an AWB and TMS credentials to initiate the recovery workflow.
2. FastAPI receives the request and starts the workflow.
3. The conversation workflow initiates customer communication.
4. Intent processing identifies the customer's response.
5. Rule and action validation checks permitted actions.
6. The customer interacts through the web chat.
7. The system collects the customer's response and confirmation.
8. Required information and consent are validated.
9. The appropriate outcome is written back to the TMS.
10. Conversation events and shipment outcomes are stored.
11. The operations dashboard displays progress, metrics and timelines.

Customer messages return to the backend through the chat interface. The workflow processes each response, validates the proposed action and performs a TMS write-back when the required information and confirmation are available.

## 5. Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, FastAPI |
| API server | Uvicorn |
| Data persistence | SQLite |
| HTTP integration | Requests |
| Intent and action handling | Rule-based engine |
| Optional LLM classification | Groq |
| Customer interface | HTML, CSS, JavaScript |
| Operations dashboard | HTML, CSS, JavaScript |
| Automated testing | Pytest |
| External integration | Dellivery mock TMS API |
| Optional voice integration | Twilio workflow |

## 6. Repository Structure

```text
dellivery-ndr-rescue/
|
|-- src/
|   |-- agents/          # Intent and rule-based agent logic
|   |-- api/             # FastAPI routes and web interfaces
|   |-- config/          # Brand and application configuration
|   |-- services/        # TMS, conversation and workflow services
|   |-- utils/           # Utilities and focused tests
|
|-- tests/               # Automated project tests
|
|-- docs/
|   |-- architecture.png
|   |-- discovery.md
|   |-- demo.md
|
|-- eval/
|   |-- evaluate_dataset.py
|   |-- results.json
|
|-- requirements.txt
|-- .env.example
|-- .gitignore
|-- ARCHITECTURE.md
|-- README.md
```

Local environment files, virtual environments and runtime data should not be committed.

## 7. Getting Started

### Prerequisites

- Python 3.10 or a compatible newer version.
- Git.
- Access to the Dellivery mock TMS API for integration testing.

### Step 1: Clone the repository

```powershell
git clone https://github.com/Nisha-Lohar04/dellivery-ndr-rescue.git
cd dellivery-ndr-rescue
```

### Step 2: Create a virtual environment

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### Step 3: Install dependencies

```powershell
pip install -r requirements.txt
```

### Step 4: Configure environment variables

Create your local environment file:

```powershell
Copy-Item .env.example .env
```

Open `.env` and configure the settings required for your chosen workflow.

At minimum, enable the evaluation API when using the evaluator endpoints:

```env
EVAL_API_ENABLED=true
```

The TMS base URL is configured in `.env.example`. A valid TMS API key is required for sandbox operations.

Never commit `.env` or expose API credentials.

### Step 5: Start the application

```powershell
uvicorn src.api.main:app --reload
```

The application is available at:

| Interface | Local URL |
|---|---|
| Health check | http://127.0.0.1:8000/health |
| API documentation | http://127.0.0.1:8000/docs |
| Customer chat | http://127.0.0.1:8000/chat |
| Operations dashboard | http://127.0.0.1:8000/ops |
| Evaluation API status | http://127.0.0.1:8000/api/eval/status |


### Test Access

No login is required to access the customer chat or operations dashboard in the current prototype.

- Customer chat: `/chat`
- Operations dashboard: `/ops`
- API documentation: `/docs`

The application does not currently implement a separate operator authentication or role-based access control system. Do not use real customer data or expose the prototype as a production operations system.

## 8. Evaluator API

The evaluation endpoints allow automated tests to start a conversation for a shipment and submit customer messages.

Enable the endpoints using:

```env
EVAL_API_ENABLED=true
```

### Start a conversation

**Endpoint**

```http
POST /api/eval/conversations
```

**Request body**

```json
{
  "awb": "SHIPMENT_AWB",
  "tms_api_key": "YOUR_TMS_API_KEY"
}
```

**Response structure**

```json
{
  "conversation_id": "conversation-id",
  "messages": [
    {
      "text": "Opening customer message"
    }
  ]
}
```

### Send a customer message

**Endpoint**

```http
POST /api/eval/conversations/{conversation_id}/messages
```

**Request body**

```json
{
  "text": "Please arrange delivery tomorrow."
}
```

The response contains the agent's replies after processing the customer message and applicable workflow actions.

The evaluator can then inspect the shipment in the TMS sandbox to verify the resulting state.

**Important:** A conversational confirmation is not proof of a successful TMS update. Verify the actual shipment state.

## 9. Evaluation Results

The project includes an evaluation harness for the supplied 300-conversation dataset.

Run:

```powershell
python .\eval\evaluate_dataset.py
```

The evaluation reports:
- Overall expected-action matches.
- Results by language.
- Results by expected action.
- Failed cases.

Detailed results are available in:

```text
eval/results.json
```

**Recorded result: 300/300 expected actions matched on the supplied evaluation dataset.**

This is a dataset-specific evaluation result. It does not establish 100% accuracy in real-world customer conversations.

The project also includes automated tests covering the core workflows.

Run:

```powershell
python -m pytest -q
```

Latest recorded test result:

```text
92 passed, 48 subtests passed
```

LLM cost estimation: The operations metrics endpoint can report estimated LLM token cost and cost per rescued shipment when token usage is recorded and input/output token rates are configured. This is an LLM usage estimate, not the total operational cost of rescuing a shipment.

## 10. Safety and Reliability

Customer communication and shipment updates require careful handling.

The system includes the following safeguards:

- **PII protection:** Common email addresses and Indian mobile numbers are masked in stored conversation messages. Additional identifiers, including AWB-like references and pincodes, are masked before messages are sent to the LLM classifier.
- **Action validation:** Proposed actions are checked against permitted operations.
- **Customer consent:** Confirmation is required for applicable recovery actions.
- **Opt-out:** STOP requests change the conversation status to opted out.
- **No false promises:** Refunds and discounts are not presented as available outcomes.
- **TMS reliability:** Retries, backoff and idempotency protect integration operations.
- **Address validation:** Pincode serviceability is checked before an address update.
- **Human oversight:** Operators can take over conversations that need intervention.

## 11. Configuration and Optional Integrations

See [.env.example](.env.example) for the available environment variables.

- **TMS:** Provides shipment and NDR information and receives recovery updates.
- **Groq:** Optional intent-classification integration.
- **Twilio:** Optional outbound voice workflow. It is disabled by default and has not been verified through a live outbound call.

External integrations should only be enabled when correctly configured and authorized.

### AI Usage Log

**Runtime AI usage**

- The primary conversation decision mechanism is a Python rule-based engine.
- Groq is an optional fallback for messages that cannot be confidently classified by the rules.
- The Groq classifier uses an explicit allowlist of supported actions.
- The LLM classifies intent; application services validate and execute shipment actions.
- Common personal identifiers, pincodes and AWB-like references are masked before messages are sent to the LLM classifier.
- When Groq is not configured or classification fails, the application follows its rule-based fallback behavior.
- When valid token usage information is returned, the application records model name, prompt tokens, completion tokens and total tokens in the separate Groq usage database.
- Groq is not configured in the current Render deployment, so the deployed workflow primarily uses rule-based classification.

**Development assistance**

ChatGPT was used as a development assistant for implementation guidance, debugging, code review and documentation support. It is not a runtime dependency of the deployed application.

**Important:** The application does not claim that every customer message is processed by an LLM. Rule-based classification remains the primary decision mechanism.

## 12. Known Limitations

This project is a prototype built against the supplied mock TMS environment.

- The customer interface is a WhatsApp-style web chat, not a production WhatsApp integration.
- The TMS integration targets the provided sandbox API.
- Live outbound voice calling has not been demonstrated.
- The deployed free-tier service does not provide persistent SQLite storage across restarts or redeployments; conversation history and operational records may be lost.
- Evaluation results reflect the supplied dataset and do not guarantee production performance.
- A successful reattempt scheduling operation does not guarantee that the shipment will ultimately be delivered.
- The application is deployed on Render's free tier, which may introduce cold-start delays after periods of inactivity.

A production rollout would require durable managed storage, monitoring, operational access controls, integration hardening and a measured pilot.

## 13. Further Documentation

- [Architecture](ARCHITECTURE.md) — system components, data flow and engineering decisions.
- [Discovery Note](docs/discovery.md) — business context, users, workflow, scope, metrics and risks.
- [Evaluator Demo Guide](docs/demo.md) — instructions for demonstrating the application and verifying outcomes.

---

**Project:** Dellivery NDR Rescue
**Program:** AccioJob India AI Open
**Focus:** Forward Deployed Engineering · AI-assisted workflow automation · TMS integration
