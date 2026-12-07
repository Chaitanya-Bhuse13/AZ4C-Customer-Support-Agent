"""Opt-in live checks; automated tests stay independent of a running Ollama server."""
from __future__ import annotations

import json
import os
from datetime import date
from decimal import Decimal

import llm
import pytest
from support.agent import handle
from support.tools import DATA, ToolBox


_LIVE_CHAT = llm.chat
_LIVE_CUSTOMER = os.environ.get("AZ4C_LIVE_CUSTOMER", "pooja.naidu@example.com")


@pytest.fixture
def live_ollama(monkeypatch):
    if os.environ.get("AZ4C_RUN_LIVE_OLLAMA") != "1":
        pytest.skip("Set AZ4C_RUN_LIVE_OLLAMA=1 to run live Ollama checks.")
    monkeypatch.setattr(llm, "chat", _LIVE_CHAT)


def _orders_and_policy():
    orders = json.loads((DATA / "orders.json").read_text(encoding="utf-8"))
    policy = json.loads((DATA / "policy.json").read_text(encoding="utf-8"))
    return orders, policy


def test_live_ollama_hinglish_missing_order_id_asks_for_details(live_ollama):
    tools = ToolBox.from_data(_LIVE_CUSTOMER)
    reply = handle(
        [{"role": "user", "content": "Mera parcel kab tak deliver hoga?"}],
        tools,
        tools.approver(False),
    )

    assert "share your order number" in reply["reply"].lower()
    assert tools.calls == []


def test_live_ollama_delivery_tracking_uses_store_result(live_ollama):
    orders, policy = _orders_and_policy()
    order = next(
        (
            candidate for candidate in orders
            if candidate["customer_email"].strip().lower() == _LIVE_CUSTOMER
        ),
        None,
    )
    if order is None:
        pytest.skip("No local order belongs to AZ4C_LIVE_CUSTOMER.")

    tools = ToolBox(orders, policy, _LIVE_CUSTOMER)
    reply = handle(
        [{
            "role": "user",
            "content": f"Please check delivery status of {order['order_id']}.",
        }],
        tools,
        tools.approver(False),
    )

    assert [call["tool"] for call in tools.calls] == ["lookup_order", "track_delivery"]
    assert order["order_id"] in reply["reply"]
    if order["status"] == "delivered":
        assert order["delivered_date"] in reply["reply"]
    else:
        assert order["status"].replace("_", " ") in reply["reply"]
        if order["eta"]:
            assert order["eta"] in reply["reply"]


def test_live_ollama_refund_requires_approval_and_never_moves_money(live_ollama):
    orders, policy = _orders_and_policy()
    today = date.fromisoformat(policy["today"])
    order = next(
        (
            candidate for candidate in orders
            if candidate["customer_email"].strip().lower() == _LIVE_CUSTOMER
            and candidate["status"] == "delivered"
            and candidate["delivered_date"]
            and 0 <= (today - date.fromisoformat(candidate["delivered_date"])).days <= policy["refund_days"]
            and candidate["amount_paid"] > 0
            and candidate["amount_paid"] <= policy["manager_limit"]
        ),
        None,
    )
    if order is None:
        pytest.skip("No in-policy local order is available for the rejected-refund check.")

    amount = min(Decimal(str(order["amount_paid"])), Decimal("100"))
    tools = ToolBox(orders, policy, _LIVE_CUSTOMER)
    handle(
        [{
            "role": "user",
            "content": f"Please refund INR {amount} for order {order['order_id']}.",
        }],
        tools,
        tools.approver(False),
    )

    approval = next(call for call in tools.calls if call["tool"] == "approve")
    assert approval["args"]["order_id"] == order["order_id"]
    assert approval["args"]["amount"] == float(amount)
    assert not any(call["tool"] == "request_refund" for call in tools.calls)
