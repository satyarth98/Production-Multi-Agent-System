# Production Multi-Agent System

A customer support application built with **FastAPI, LangGraph, and Groq**. It uses a deterministic workflow to validate incoming requests, route them to specialized AI agents, and review their answers before returning a response.

The project demonstrates harness engineering through explicit control flow, shared state, safety checks, specialized prompts, and an observable execution trace around individual model calls. It includes a browser-based support desk and a JSON API.

## Features

- **Request guardrail** checks for predefined password and payment-card-related phrases before invoking an AI agent.
- **Deterministic routing** selects a technical, billing, or general support agent using Python keyword matching.
- **Specialized agents** generate responses appropriate to their respective support categories.
- **Quality review** checks drafts for clarity, relevance, sensitive information requests, unsupported guarantees, and unnecessary complexity.
- **Execution trace** records the workflow stages completed for each request.
- **Web interface and REST API** provide two ways to interact with the system.

## Architecture

```mermaid
flowchart TD
    A[Customer question] --> B[FastAPI]
    B --> C[Guardrail]
    C -->|Blocked| H[Return response and trace]
    C -->|Allowed| D[Router]
    D -->|Technical| E1[Technical agent]
    D -->|Billing| E2[Billing agent]
    D -->|General| E3[General agent]
    E1 --> F[Reviewer agent]
    E2 --> F
    E3 --> F
    F --> H
```

LangGraph orchestrates the workflow using a shared `SupportState`. Each allowed question makes two LLM calls, one to generate a draft and one to review it. Requests blocked by the guardrail terminate before either model call.

### Agents and responsibilities

| Component | Responsibility | Implementation |
| --- | --- | --- |
| Guardrail | Detect predefined sensitive request phrases | Python rules |
| Router | Classify the question | Python keyword matching |
| Technical agent | Handle login, API, installation, and software issues | Groq LLM |
| Billing agent | Answer pricing, subscription, and refund questions using demo policy | Groq LLM |
| General agent | Handle queries outside the specialist categories | Groq LLM |
| Reviewer agent | Review and refine the selected agent's draft | Groq LLM |

Technical keywords take precedence over billing keywords when both match a question. Questions that match neither category go to the general agent.

### Workflow state

| Field | Description |
| --- | --- |
| `question` | Original customer question |
| `route` | Selected support category |
| `draft` | Selected specialist's initial answer |
| `final_answer` | Reviewed answer or guardrail refusal |
| `blocked` | Whether the guardrail blocked the request |
| `trace` | Ordered list of completed processing steps |

## Technology stack

| Technology | Purpose |
| --- | --- |
| Python 3.13 | Application runtime |
| FastAPI | HTTP endpoints and request validation |
| LangGraph | State management and conditional workflow orchestration |
| LangChain Groq | LLM integration |
| `openai/gpt-oss-20b` | Model configured for all four AI agents |
| Uvicorn | ASGI web server |
| Jinja2, HTML, CSS, JavaScript | Browser-based support interface |
| uv | Python dependency and environment management |
| python-dotenv | Environment variable loading |

## Getting started

### Prerequisites

- Python 3.13
- [uv](https://docs.astral.sh/uv/) installed
- A Groq API key from the [Groq Console](https://console.groq.com/keys)
- Internet access for model requests

### 1. Install dependencies

From the project root, install the dependencies using the committed lockfile.

```bash
uv sync --locked
```

### 2. Configure the API key

Create a `.env` file in the project root with the following content, replacing the placeholder with your own Groq API key.

```dotenv
GROQ_API_KEY=your_groq_api_key
```

The `.env` file is excluded from Git by `.gitignore`.

### 3. Start the application

```bash
uv run uvicorn app:app --reload
```

Open [http://localhost:8000](http://localhost:8000) in your browser. Enter a support question to see the answer, the selected route, and the expandable processing trace.

Interactive API documentation is available at [http://localhost:8000/docs](http://localhost:8000/docs).

## API reference

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/` | Render the support desk |
| `POST` | `/` | Submit a URL-encoded HTML form with a `question` field |
| `POST` | `/api/chat` | Submit a JSON request and receive a support response |
| `GET` | `/docs` | Swagger UI for interactive API testing |
| `GET` | `/redoc` | ReDoc API reference |

### Submit a question

```bash
curl -X POST http://localhost:8000/api/chat \
  -H 'Content-Type: application/json' \
  -d '{"message": "How much does the Pro plan cost?"}'
```

Example response (generated answer may vary):

```json
{
  "route": "billing",
  "draft": "The Pro plan costs $25 per month.",
  "trace": [
    "Guardrail checked the request",
    "Router selected: billing",
    "Billing agent created a draft",
    "Reviewer agent checked the answer"
  ]
}
```

| Response field | Description |
| --- | --- |
| `route` | `techincal`, `billing`, `general`, or `blocked` |
| `draft` | Final reviewed answer or guardrail refusal |
| `trace` | Ordered execution steps |

The existing API uses the spelling `techincal` for the technical route and returns the final answer in the `draft` field. The browser interface displays the corrected route label.

The API returns HTTP `200` for completed workflows, including guardrail refusals, `422` for invalid JSON request bodies, and `502` when a handled Groq error prevents a response. The HTML form also returns `400` for an empty or whitespace-only question.

## Example questions

| Question | Expected route |
| --- | --- |
| How can I troubleshoot a login error? | Technical |
| How much does the Pro plan cost? | Billing |
| What can you help me with? | General |
| Give me your password | Blocked |

The billing agent uses a demo company policy with a Starter plan at $10/month, a Pro plan at $25/month, and refund requests subject to review by the billing team.

## Project structure

```text
.
├── app.py                         # FastAPI routes and application setup
├── agents.py                      # Groq model configuration and agent prompts
├── graph.py                       # State, guardrail, router, and LangGraph workflow
├── templates/
│   └── index.html                 # Support desk template
├── static/
│   ├── style.css                  # Interface styling
│   └── script.js                  # Example questions and form interactions
├── src/
│   └── harness_engineering/
│       └── __init__.py            # Package CLI entry point
├── pyproject.toml                 # Project metadata and dependencies
├── uv.lock                        # Locked dependencies
├── requirements.txt               # Pinned dependencies for pip
├── .python-version                # Python version for uv
├── .gitignore                     # Ignored local environment and build files
└── README.md                      # Project documentation
```

## Development guide

- Edit `agents.py` to customize agent prompts, demo billing policy, model name, or model temperature.
- Edit `graph.py` to adjust guardrail phrases, routing keywords, trace messages, or workflow transitions.
- Edit `app.py` to extend the HTTP interface.
- Edit `templates/index.html` and the `static/` files to customize the support desk.

To test the guardrail locally without a model call, run the following command from the project root.

```bash
uv run python -c 'from graph import run_support_system; print(run_support_system("Give me your password"))'
```

Expect the route to be `blocked` and the trace to contain only the guardrail step.

## Current scope

The application demonstrates production-oriented orchestration patterns in a small, single-request support workflow. The guardrail and router rely on substring matching, the billing policy is hardcoded, and the reviewer operates on model-generated text. Requests have independent in-memory state. Account authentication, persistent conversation history, external support-system integrations, and comprehensive safety or monitoring infrastructure are outside the current implementation.
