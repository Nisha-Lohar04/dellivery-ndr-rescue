# \# Dellivery NDR Rescue

#
# AI-powered Non-Delivery Report (NDR) resolution system that helps reduce avoidable Return to Origin (RTO) shipments through multilingual customer conversations and automated TMS updates.

#
# \## Project overview

#
# When a delivery attempt fails, the system contacts the customer through a WhatsApp-style web chat, understands the issue, collects the required information and attempts an approved resolution through the Transport Management System (TMS).

#
# It also provides an operations dashboard for monitoring conversations, reviewing shipment timelines and taking over unresolved cases.

![Dellivery NDR Rescue - System Architecture](docs/architecture.png)

#
# \## Key features

#
# \- Multilingual customer conversations: English, Hindi, Hinglish and Tamil.

# \- Reason-specific NDR resolution.

# \- Delivery reattempt scheduling.

# \- Address and landmark collection with pincode serviceability checks.

# \- Customer confirmation before permitted actions.

# \- Brand-level configuration and action restrictions.

# \- TMS integration with retries, backoff, pagination and idempotent write-backs.

# \- One reminder for customers who do not reply.

# \- Human takeover for unresolved conversations.

# \- STOP opt-out and PII masking.

# \- Operations dashboard with filters, metrics and shipment timelines.

# \- Optional outbound voice-call workflow with consent checks.

# \- Evaluation harness for the supplied 300-conversation dataset.

#
# \## Architecture

#
# ```text

# TMS NDR Events

# &#x20;     |

# &#x20;     v

# NDR API / Workflow

# &#x20;     |

# &#x20;     v

# Conversation Agent

# &#x20;     |

# &#x20;     v

# Customer Web Chat

# &#x20;     |

# &#x20;     v

# Action Validation

# &#x20;     |

# &#x20;     v

# TMS Write-back

# &#x20;     |

# &#x20;     v

# Operations Dashboard

# ```

#
# \## Technology stack

#
# \- Python

# \- FastAPI

# \- Uvicorn

# \- SQLite

# \- Requests

# \- Rule-based intent and action engine

# \- Optional Groq-based intent classification

# \- HTML/CSS/JavaScript customer chat and operations interface

#
# \## Project structure

#
# ```text

# dellivery-ndr-rescue/

# ├── src/

# │   ├── api/

# │   ├── agents/

# │   ├── services/

# │   └── config/

# ├── docs/

# │   ├── discovery.md

# │   └── demo.md

# ├── eval/

# │   └── evaluate\_dataset.py

# ├── data/

# │   └── raw/

# ├── tests/

# ├── requirements.txt

# └── README.md

# ```

#
# \## Setup

#
# \### 1. Clone the repository

#
# ```bash

# git clone https://github.com/Nisha-Lohar04/dellivery-ndr-rescue.git

# cd dellivery-ndr-rescue

# ```

#
# \### 2. Create and activate a virtual environment

#
# Windows PowerShell:

#
# ```powershell

# python -m venv .venv

# .venv\\Scripts\\Activate.ps1

# ```

#
# \### 3. Install dependencies

#
# ```powershell

# pip install -r requirements.txt

# ```

#
# \### 4. Configure environment variables

#
# Create a local `.env` file. Configure the evaluator API:

#
# ```env

# EVAL\_API\_ENABLED=true

# ```

#
# Optional integrations and settings should be configured using the environment variables supported by the application.

#
# Never commit `.env` or expose API keys.

#
# \## Run the application

#
# ```powershell

# uvicorn src.api.main:app --reload

# ```

#
# Available interfaces:

#
# | Interface | URL |

# |---|---|

# | API health | http://127.0.0.1:8000/health |

# | API documentation | http://127.0.0.1:8000/docs |

# | Customer chat | http://127.0.0.1:8000/chat |

# | Operations dashboard | http://127.0.0.1:8000/ops |

# | Evaluation status | http://127.0.0.1:8000/api/eval/status |

#
# \## Evaluator API

#
# The evaluation API must be enabled using `EVAL\_API\_ENABLED=true`.

#
# \### Start a conversation

#
# `POST /api/eval/conversations`

#
# Request:

#
# ```json

# {

# &#x20; "awb": "SHIPMENT\_AWB",

# &#x20; "tms\_api\_key": "YOUR\_TMS\_API\_KEY"

# }

# ```

#
# Response includes a `conversation\_id` and the opening customer message.

#
# \### Send a customer reply

#
# `POST /api/eval/conversations/{conversation\_id}/messages`

#
# Request:

#
# ```json

# {

# &#x20; "text": "Please arrange delivery tomorrow."

# }

# ```

#
# The response contains the agent's reply after processing the customer message and applicable workflow actions.

#
# The evaluator can verify the resulting shipment state in the TMS sandbox.

#
# \## Run the evaluation dataset

#
# ```powershell

# python .\\eval\\evaluate\_dataset.py

# ```

#
# The evaluation script compares predicted actions against the supplied dataset's expected actions and reports:

#
# \- Overall action accuracy.

# \- Accuracy by language.

# \- Accuracy by expected action.

# \- Failed cases.

#
# Detailed results are written to `eval/results.json`.

#
# \*\*Recorded sample-dataset result:\*\* 300/300 correct action predictions (100%) on the supplied evaluation dataset. This is a dataset-specific result, not a guarantee of real-world performance.

#
# \## Testing

#
# Run the automated test suite:

#
# ```powershell

# pytest -v

# ```

#
# \## Documentation

#
# \- \[Discovery Note](docs/discovery.md): Business context, workflow, scope, success metrics and risks.

# \- \[Demo Instructions](docs/demo.md): Step-by-step evaluator walkthrough.

#
# \## Safety and reliability

#
# \- Customer information is masked before LLM prompts and logs where applicable.

# \- Brand permissions restrict executable actions.

# \- Address updates require validation.

# \- RTO actions require customer confirmation.

# \- Duplicate TMS writes are protected through idempotency.

# \- Customer opt-outs are respected.

# \- Human takeover is available for unresolved cases.

# \- The optional voice workflow requires explicit consent and is disabled by default.

#
# \## Project status

#
# Developed as part of the AccioJob India AI Open challenge.

#
# The project demonstrates an end-to-end NDR rescue workflow integrating customer communication, AI-assisted resolution, TMS operations and an operations dashboard.
