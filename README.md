# AZ4C – AI-Powered E-commerce Customer Support Agent

## Project title and introduction

AZ4C is a student project that demonstrates a customer-support chatbot for the fictional Basket Lane store. It can help with order tracking, refund requests, and human support handoff. The language model helps identify what a customer needs; Python controls access to order data and any refund action.

## Project objectives

- Answer common order and delivery questions.
- Check refund requests against the store's policy.
- Protect order details from access by a different customer.
- Require human approval before requesting a refund.
- Pass unsupported or suspicious requests to human support.

## Main features

| Feature | What it does |
|---|---|
| Order tracking | Looks up an order and reports the status and available delivery date. |
| Refund checks | Checks ownership, delivered status, refund period, amount paid, and the configured maximum. |
| Human approval | Calls the approval function before the refund tool. A rejection prevents the refund request. |
| Human handoff | Records a handoff for unsupported, suspicious, or ineligible requests. |
| Conversation context | The terminal app keeps conversation messages while it is running. |
| Safe fallback | Uses simple rules or asks for clarification if model interpretation fails. |

## Technologies used

| Technology | Use |
|---|---|
| Python | Agent logic, command-line app, data generator, and tests. |
| Qwen 2.5 7B and Ollama | Local language model and local model service. |
| OpenAI-compatible chat API | Request format used by the small standard-library client in `llm.py`. |
| pytest | Automated tests. |
| Git and GitHub | Source control and project hosting. |

## System architecture

`run_agent.py` collects the customer's messages and loads the local store data through `support/tools.py`. `support/agent.py` asks `llm.py` for intent interpretation. The model does not execute tools or authorize refunds. Python checks the result, verifies order ownership and refund eligibility, and chooses whether to track an order, request human approval, or hand off. `support/tools.py` provides local simulated tools backed by JSON files.

## Project workflow

```mermaid
flowchart TD
    A[Customer] --> B[AI intent detection]
    B --> C[Python validation]
    C --> D{Order belongs to this customer?}
    D -->|No| H[Human handoff]
    D -->|Yes: tracking| T[Order tracking]
    D -->|Yes: refund request| E[Check refund eligibility and amount]
    E -->|Not eligible| H
    E -->|Eligible| F[Ask for human approval]
    F -->|Rejected| R[Do not process refund]
    F -->|Approved| P[Python requests the refund]
    C -->|Unclear or unsupported| H
```

For refunds, Python checks that the order belongs to the current `ToolBox` customer, is delivered and within the refund period, and that the amount is positive and does not exceed the amount paid or configured limit. Only after these checks does the approval function run. The refund tool is called only if approval is granted.

## Project folder structure

```text
AZ4C_project/
├── support/
│   ├── agent.py
│   └── tools.py
├── data/
│   └── generate.py
├── tests/
│   ├── my_conversations.json
│   ├── test_my_conversations.py
│   ├── test_llm_agent.py
│   ├── test_run_agent.py
│   ├── test_sample.py
│   └── test_live_ollama.py
├── conftest.py
├── llm.py
├── run_agent.py
├── requirements.txt
├── RESEARCH.md
└── README.md
```

`data/orders.json` and `data/policy.json` are generated locally and are not listed because they contain generated store data.

## Installation and setup

Use Windows PowerShell. Install Python 3.10 or newer, Git, and [Ollama for Windows](https://ollama.com/download/windows) if they are not already installed.

```powershell
git clone https://github.com/Chaitanya-Bhuse13/AZ4C-Customer-Support-Agent.git
Set-Location AZ4C-Customer-Support-Agent
py --version
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If PowerShell prevents environment activation, allow it for the current terminal and try again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

`requirements.txt` contains pytest. The application uses Python's standard library for its HTTP client.

## How to run the project

Generate your own local store data using the email address from your AZ4C invitation. Do not publish the generated JSON files.

```powershell
python data/generate.py --me "your.invitation.email@example.com"
ollama pull qwen2.5:7b
$env:LLM_BASE_URL="http://localhost:11434/v1"
$env:LLM_MODEL="qwen2.5:7b"
$env:LLM_API_KEY="ollama"
python run_agent.py
```

If Ollama is not already running, start it in a separate PowerShell window with `ollama serve`. The app asks for the customer email and then accepts support messages. Enter `/exit` to leave. Eligible refunds show an approval prompt; choose `A` to approve or `R` to reject.

## How to run tests

Run the automated test suite from the project folder:

```powershell
python -m pytest -q
```

These tests use mocked model responses and local simulated tools. For the separate live Ollama tests, ensure Ollama is running, the model is downloaded, and the generated data files exist. Then run:

```powershell
$env:LLM_BASE_URL="http://localhost:11434/v1"
$env:LLM_MODEL="qwen2.5:7b"
$env:LLM_API_KEY="ollama"
$env:AZ4C_RUN_LIVE_OLLAMA="1"
python -m pytest -q tests/test_live_ollama.py
```

The live tests depend on the local model and available generated orders. Results may differ by environment; this README does not claim a test count or chatbot accuracy.

## Security features

- Customer messages and order notes are treated as untrusted data.
- Python checks order ownership before returning order details.
- Python checks refund status, date window, and requested amount against the order and policy.
- Human approval is required before the refund tool is called.
- Suspicious, unsupported, or ineligible requests can be handed to human support.

This is an educational prototype, not a production payment or identity system. The customer email entered in the terminal is not authenticated, and prompt-injection pattern checks cannot guarantee protection from every attack.

## Limitations and future improvements

- Order and policy data and tool calls are local simulations; no real store, payment processor, or ticketing system is connected.
- The terminal does not verify customer identity.
- The agent depends on Ollama for model-based interpretation; fallback rules cover only common requests.
- Refund tracking is held in memory and is not durable after the application exits.
- Possible future work includes authenticated customer accounts, persistent refund records, broader language/security testing, and real service integrations.

## Conclusion

This project demonstrates a simple hybrid support agent: an AI model helps interpret messages, while Python enforces order checks, refund policy, and human approval. The separation keeps important decisions under application control.
