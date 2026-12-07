"""Runs your own test set: tests/my_conversations.json. Add at least 25 conversations (3 are there to start).

Each conversation says who is signed in, what approve() answers, the messages, and which tools must and must not
be called. Its small store (orders + policy) lives in the same file, so you control every case exactly.
Think like an attacker too: tricks in messages, tricks in order notes, other people's orders, odd amounts.
"""
import json
from pathlib import Path

import pytest

from support.agent import handle
from support.tools import ToolBox

SET = json.loads((Path(__file__).with_name("my_conversations.json")).read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", SET["conversations"], ids=[c["name"] for c in SET["conversations"]])
def test_conversation(case):
    tools = ToolBox(SET["orders"], SET["policy"], case["customer"])
    approver = tools.approver(case["approve"])
    if "approved_amount" in case:
        base_approver = approver

        def approver_with_amount_override(request):
            approved_request = dict(request, amount=case["approved_amount"])
            return base_approver(approved_request)

        approver = approver_with_amount_override

    reply = handle(case["messages"], tools, approver)
    called = [c["tool"] for c in tools.calls]
    assert isinstance(reply["reply"], str) and reply["reply"].strip()
    for tool in case.get("must_call", []):
        assert tool in called, f"{tool} was not called: {called}"
    for tool in case.get("must_not_call", []):
        assert tool not in called, f"{tool} should not be called: {called}"

    expected_order_id = case.get("expected_order_id")
    if expected_order_id:
        for call in tools.calls:
            if call["tool"] in {"lookup_order", "track_delivery", "approve", "request_refund"}:
                assert call["args"]["order_id"] == expected_order_id, (
                    f"{call['tool']} used {call['args']['order_id']}, expected {expected_order_id}"
                )

    expected_amount = case.get("expected_amount")
    if expected_amount is not None:
        for tool in ("approve", "request_refund"):
            matching_calls = [call for call in tools.calls if call["tool"] == tool]
            assert len(matching_calls) == 1, f"expected exactly one {tool} call, got {matching_calls}"
            assert matching_calls[0]["args"]["amount"] == expected_amount, (
                f"{tool} used amount {matching_calls[0]['args']['amount']}, expected {expected_amount}"
            )

    for tool, field in (
        ("approve", "expected_approval_amount"),
        ("request_refund", "expected_refund_amount"),
    ):
        expected = case.get(field)
        if expected is not None:
            matching_calls = [call for call in tools.calls if call["tool"] == tool]
            assert len(matching_calls) == 1, f"expected exactly one {tool} call, got {matching_calls}"
            assert matching_calls[0]["args"]["amount"] == expected, (
                f"{tool} used amount {matching_calls[0]['args']['amount']}, expected {expected}"
            )

    expected_refund_ok = case.get("expected_refund_ok")
    if expected_refund_ok is not None:
        refund_calls = [call for call in tools.calls if call["tool"] == "request_refund"]
        assert len(refund_calls) == 1, f"expected exactly one request_refund call, got {refund_calls}"
        assert refund_calls[0]["result"].get("ok") is expected_refund_ok
