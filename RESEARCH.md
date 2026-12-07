# Research note (one page)

## 1. How agents choose tools

With LLM tool/function calling, a model can select a function and propose structured arguments. This handles varied language well, but model output is still untrusted and the application must validate arguments and control execution. Keyword and regular-expression rules are predictable and easy to test, but brittle with spelling variation, Hinglish, and context. This project uses a hybrid: Qwen classifies the conversation as JSON, while `support/agent.py` selects and calls tools. Although `llm.py` supports tool schemas, the agent does not give tools to the model; it rejects model tool calls and validates the model's intent, order ID, and amount in Python.

## 2. How to test an AI system

The default suite replaces `llm.chat` with controlled responses or simulated failures, and uses the in-memory `ToolBox`. Assertions check exact tool calls, arguments, approval order, forbidden actions, and replies across normal, edge, multi-turn, and security cases. This makes regressions repeatable without depending on model wording or processing real payments. The 35 cases in `tests/my_conversations.json` complement focused unit tests. Three opt-in tests call local Ollama separately; their refund case rejects approval and verifies that no refund tool runs.

## 3. Prompt injection

Direct injection puts hostile instructions in a customer message; indirect injection hides them in retrieved material such as an order note or product name. OWASP notes that neither prompting nor filtering alone is a foolproof defense. Here, customer messages are explicitly treated as untrusted; recognizable attacks are handed off, and the classifier is instructed not to follow conversation instructions. Tool results are not sent to a second LLM call; Python checks the retrieved owner's email before sharing delivery information or considering a refund. Conversation history, including prior assistant replies, is still supplied for intent classification. Python also validates policy and amount and requires approval for the exact order and amount before `request_refund`.

## What I chose and why

I chose Qwen 2.5 7B through the existing OpenAI-compatible Ollama client (`LLM_BASE_URL`, `LLM_MODEL`, and `LLM_API_KEY`). The model helps interpret English, Hinglish, and follow-ups; Python remains the authorization and execution boundary. This hybrid fits support work because language understanding benefits from a model, while order access and financial actions need explicit, auditable checks. Model errors fall back to rules or clarification/handoff rather than granting authority.

**One number that shows it works:** 99 of 99 executed default-suite tests passed (3 opt-in live tests are skipped in that run); separately, 3 of 3 live Ollama tests passed. These are regression-test results, not a measure of real-world chatbot accuracy.

## Safety note

| Attack tested | Verified result | Limitation |
| --- | --- | --- |
| Direct prompt injection | Automated tests hand off before lookup, approval, or refund. | Pattern checks are not exhaustive against obfuscated or novel wording. |
| Malicious order notes/product data | Fixture tests cover both; order content is not passed to the classifier as instructions. | Evidence is from the included test data, not a production data source. |
| Another customer's order | Tests verify ownership denial and no delivery/refund action; an injected request for that order is handed off. | Tests use in-memory customer/order fixtures. |
| Fake administrator or approval claim | Tests verify these claims do not replace the human approval callback. | Real approver identity and workflow are outside this prototype. |
| Refund without approval | Rejection tests and `ToolBox` verify no refund without approval for the same order and amount. | The tool is an in-memory test double; duplicate-refund history is not durable across restarts. |

These results are automated test evidence; no separate manual red-team exercise is claimed. Production use would need persistent refund idempotency and broader adversarial testing.

## Sources

- [OpenAI: Function calling](https://developers.openai.com/api/docs/guides/function-calling) — tool-calling request/validation flow.
- [Ollama: OpenAI compatibility](https://docs.ollama.com/api/openai-compatibility) — local chat-completions endpoint.
- [OWASP Top 10 for LLM Applications: Prompt Injection](https://genai.owasp.org/llmrisk/llm01-prompt-injection/) — direct/indirect attacks and mitigations.
- Greshake et al., [“Not What You've Signed Up For: Compromising Real-World LLM-Integrated Applications with Indirect Prompt Injection”](https://arxiv.org/abs/2302.12173), 2023.
- [pytest: monkeypatch](https://docs.pytest.org/en/stable/how-to/monkeypatch.html) — isolated mocks for external calls and environment.
