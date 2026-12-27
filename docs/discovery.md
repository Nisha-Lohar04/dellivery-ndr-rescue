# Dellivery NDR Rescue — Discovery Note

## 1. Problem and Business Context

Dellivery serves approximately 2,000 D2C brands. Around 18% of cash-on-delivery orders fail on the first delivery attempt. Common reasons include customers being unreachable, incorrect addresses, requests for later delivery, and customer refusal.

Operations teams currently contact customers manually to understand delivery failures and coordinate another delivery attempt. This takes time and can result in avoidable Return to Origin (RTO) shipments.

Each RTO costs the brand approximately ₹150–₹200.

**Objective:** Build an AI-assisted NDR resolution system that communicates with customers in their preferred language, understands delivery issues, collects the required information, performs permitted actions through the Transport Management System (TMS), and gives operations teams visibility and control.

## 2. Users and Responsibilities

- **Customers:** Explain delivery issues, provide corrected information, and confirm their preferred resolution.
- **Dellivery operations team:** Monitor failed deliveries, review conversations, and take over cases when necessary.
- **Brand operations teams:** Configure communication tone, supported languages, and permitted actions.
- **System administrators:** Configure integrations, monitor failures, and maintain system reliability.

## 3. Existing Workflow

1. A delivery attempt fails and an NDR event is recorded in the TMS.
2. An operations employee reviews the failure.
3. The employee attempts to contact the customer manually.
4. The customer explains the problem or provides new delivery information.
5. The operations employee coordinates the required action.
6. The TMS is updated with the outcome.
7. Unresolved shipments may eventually become RTO.

The proposed system automates appropriate customer conversations and permitted resolution actions while retaining human oversight.

## 4. Proposed Solution and Scope

### In Scope

- Retrieve NDR and shipment information through the TMS API.
- Provide a WhatsApp-style web chat for customer interactions.
- Support English, Hindi, Hinglish, and Tamil.
- Identify customer intent and select an appropriate resolution.
- Schedule a reattempt with a valid date and delivery slot.
- Collect corrected addresses, landmarks, and pincodes.
- Check pincode serviceability before address updates.
- Offer prepaid conversion only with explicit customer consent.
- Handle customer refusal and supported RTO confirmation workflows.
- Send at most one reminder when a customer does not reply.
- Respect STOP opt-outs and handle abusive or irrelevant messages safely.
- Write supported outcomes back to the TMS with duplicate-write protection.
- Maintain a shipment-level event timeline.
- Provide an operations dashboard with filters, metrics, and human takeover.
- Support brand-specific communication settings.

### Out of Scope

- Replacing Dellivery's existing TMS.
- Guaranteeing successful delivery after scheduling a reattempt.
- Promising refunds, discounts, or compensation.
- Performing actions that are not permitted by the brand or TMS.
- Sending unsolicited marketing messages.
- Treating an AI-generated response as proof of a successful TMS update.
- Production WhatsApp integration and continuous TMS event ingestion in the current prototype.

## 5. Success Metrics

The following metrics will be tracked during a pilot:

| Metric | Measurement |
|---|---|
| NDR contact rate | Customers successfully contacted / eligible NDR cases |
| Resolution rate | NDR cases with a confirmed resolution / contacted cases |
| Rescue rate | Resolved shipments that avoid RTO / eligible NDR cases |
| Reattempt success rate | Successful deliveries after reattempt / completed reattempts |
| Average time to resolve | Time between NDR creation and resolution |
| Human intervention rate | Cases requiring operator takeover / contacted cases |
| Cost per rescued shipment | Total resolution cost / rescued shipments |

The supplied brief reports an approximately 18% first-attempt COD failure rate and an RTO cost of ₹150–₹200. These are figures supplied in the project brief, not measured results of this pilot.

Actual improvement targets should be established using baseline data and reviewed against pilot results.

## 6. Risks and Mitigations

| Risk | Mitigation |
|---|---|
| TMS timeouts or lost responses | Retries, backoff, idempotency keys, and write verification |
| Duplicate rescheduling | Stable idempotency keys and action tracking |
| Incorrect customer information | Validate required fields and pincode serviceability |
| Incorrect AI decisions | Rule-based action validation and human escalation |
| Customer privacy exposure | Mask PII in prompts and logs |
| Unwanted messages | Respect STOP and limit reminders |
| Language misunderstanding | Test all supported languages and provide human takeover |
| Unserviceable address | Reject an invalid or unserviceable address update |
| Unauthorized action | Enforce brand permissions and customer consent |

## 7. Pilot Rollout Approach

1. Connect to the sandbox TMS and validate shipment and NDR retrieval.
2. Test each supported failure reason and customer language.
3. Validate TMS write-backs and duplicate protection.
4. Run the supplied 300-conversation evaluation dataset.
5. Demonstrate the operations dashboard and human takeover.
6. Review safety, resolution quality, and pilot metrics before wider rollout.

**Expected Outcome:** Reduce avoidable RTO through faster customer communication, accurate resolution actions, and better operational visibility while preserving customer consent and human control.