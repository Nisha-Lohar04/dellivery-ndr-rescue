\# Dellivery NDR Rescue — Evaluator Demo Guide



\## 1. Start the application



Activate the virtual environment and install dependencies if needed.



Enable the evaluation API in the local `.env` file:



```env

EVAL\_API\_ENABLED=true

```



Start the server:



```powershell

uvicorn src.api.main:app --reload

```



Verify:



\- Health: `http://127.0.0.1:8000/health`

\- Evaluation status: `http://127.0.0.1:8000/api/eval/status`

\- Customer chat: `http://127.0.0.1:8000/chat`

\- Operations dashboard: `http://127.0.0.1:8000/ops`

\- API documentation: `http://127.0.0.1:8000/docs`



The evaluation status should report that the evaluation API is enabled.



\## 2. Start an NDR conversation



Use an AWB belonging to an open NDR shipment in the TMS sandbox.



Send:



```http

POST /api/eval/conversations

Content-Type: application/json

```



Request:



```json

{

&#x20; "awb": "SHIPMENT\_AWB",

&#x20; "tms\_api\_key": "YOUR\_TMS\_API\_KEY"

}

```



Record the returned `conversation\_id` and inspect the opening message.



\## 3. Simulate a customer response



Send:



```http

POST /api/eval/conversations/{conversation\_id}/messages

Content-Type: application/json

```



Example:



```json

{

&#x20; "text": "Please arrange delivery tomorrow."

}

```



Inspect the agent's response.



Continue the conversation with the information or confirmation requested by the agent.



\## 4. Demonstrate different resolution scenarios



Use suitable open NDR shipments to demonstrate:



1\. Customer unavailable — arrange another delivery attempt.

2\. Address issue — collect corrected address information and validate the pincode.

3\. Delivery timing issue — collect the customer's preferred date and slot.

4\. Customer refusal — handle the response and follow the appropriate workflow.

5\. No customer response — demonstrate the single reminder and human handoff.

6\. Language handling — test English, Hindi, Hinglish and Tamil.



Use only actions permitted by the configured brand settings.



\## 5. Verify TMS write-back



After a successful resolution:



\- Inspect the shipment in the TMS sandbox.

\- Verify the updated delivery or address information.

\- Confirm that the appropriate outcome was recorded.

\- Check that duplicate requests do not produce duplicate write-backs.



A conversation response alone should not be treated as proof of a successful TMS update.



\## 6. Demonstrate the operations dashboard



Open:



`http://127.0.0.1:8000/ops`



Demonstrate:



\- Conversation listing.

\- Conversation status and filters.

\- Individual conversation details.

\- Shipment-level event timeline.

\- Human takeover.

\- Operational metrics, including contacted, resolved, rescued and average time to resolve.



\## 7. Run the evaluation dataset



From the project root:



```powershell

python .\\eval\\evaluate\_dataset.py

```



Review the reported overall accuracy, language breakdown, action breakdown and failed cases.



The detailed output is saved to:



```text

eval/results.json

```



\## 8. Safety checks



Demonstrate or explain:



\- STOP opt-out handling.

\- Customer confirmation before RTO.

\- Brand-level action restrictions.

\- Pincode serviceability validation.

\- PII masking.

\- Human handoff for unresolved conversations.

\- Consent requirement for optional outbound voice calls.



\## 9. Expected demonstration outcome



The evaluator should be able to follow an NDR from its initial TMS event through customer communication, resolution processing, TMS write-back and operations visibility.



The system should preserve customer consent, prevent duplicate actions and provide human oversight when automation cannot safely resolve a case.



\## Important notes



\- Use valid sandbox shipment identifiers and TMS credentials.

\- Do not use production customer data or credentials.

\- Keep optional external integrations disabled unless explicitly configured and authorized.

\- The optional outbound voice feature is disabled by default.
