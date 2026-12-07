import run_agent


def test_terminal_preserves_history_and_prints_agent_replies(monkeypatch, capsys):
    inputs = iter([
        "pooja.naidu@example.com",
        "Hi there",
        "Thanks",
        "/exit",
    ])
    monkeypatch.setattr("builtins.input", lambda _prompt="": next(inputs))
    monkeypatch.setattr(run_agent.ToolBox, "from_data", lambda _customer: object())
    conversations = []

    def fake_handle(conversation, _tools, _approve):
        conversations.append(list(conversation))
        return {"reply": f"Agent response {len(conversations)}"}

    monkeypatch.setattr(run_agent, "handle", fake_handle)

    assert run_agent.main() == 0
    assert len(conversations) == 2
    assert conversations[1] == [
        {"role": "user", "content": "Hi there"},
        {"role": "assistant", "content": "Agent response 1"},
        {"role": "user", "content": "Thanks"},
    ]
    output = capsys.readouterr().out
    assert "Support: Agent response 1" in output
    assert "Support: Agent response 2" in output


def test_terminal_requires_explicit_human_approval(monkeypatch, capsys):
    inputs = iter([
        "pooja.naidu@example.com",
        "Please refund my order",
        "no",
        "Reject",
        "/exit",
    ])
    monkeypatch.setattr("builtins.input", lambda _prompt="": next(inputs))
    monkeypatch.setattr(run_agent.ToolBox, "from_data", lambda _customer: object())
    decisions = []

    def fake_handle(_conversation, _tools, approve):
        decisions.append(approve({
            "order_id": "BL-12345",
            "amount": 500.0,
            "reason": "Customer refund request",
        }))
        return {"reply": "No refund was requested."}

    monkeypatch.setattr(run_agent, "handle", fake_handle)

    assert run_agent.main() == 0
    assert decisions == [False]
    output = capsys.readouterr().out
    assert "Please enter A/Approve or R/Reject" in output
    assert "Refund rejected by the human operator." in output
