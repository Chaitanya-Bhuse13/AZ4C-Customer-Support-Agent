"""Interactive terminal chat for the AZ4C support agent."""
from __future__ import annotations

import json

from support.agent import handle
from support.tools import ToolBox


def main() -> int:
    print("Basket Lane Support Agent")
    print("Enter /exit at any prompt to leave.")
    customer = input("Signed-in customer email: ").strip()
    if not customer:
        print("A customer email is required.")
        return 1

    try:
        tools = ToolBox.from_data(customer)
    except FileNotFoundError as exc:
        print(f"Store data file not found: {exc.filename}")
        print("Generate data/orders.json and data/policy.json before starting the agent.")
        return 1
    except json.JSONDecodeError as exc:
        print(f"Store data contains invalid JSON: {exc}")
        return 1

    conversation: list[dict] = []
    exit_requested = False

    def approve_refund(request: dict) -> bool:
        nonlocal exit_requested
        print(
            "\nHuman approval required:"
            f"\n  Order: {request['order_id']}"
            f"\n  Amount: INR {request['amount']:.2f}"
            f"\n  Reason: {request['reason']}"
        )
        while True:
            try:
                decision = input("Choose [A]pprove or [R]eject: ").strip().casefold()
            except EOFError:
                print("\nInput ended; refund rejected.")
                return False

            if decision in {"a", "approve"}:
                print("Refund approved by the human operator.")
                return True
            if decision in {"r", "reject"}:
                print("Refund rejected by the human operator.")
                return False
            if decision == "/exit":
                exit_requested = True
                print("Exiting; refund rejected.")
                return False
            print("Please enter A/Approve or R/Reject. No other response approves.")

    while not exit_requested:
        try:
            customer_message = input("\nYou: ")
        except EOFError:
            print("\nGoodbye.")
            break
        if customer_message.strip().casefold() == "/exit":
            print("Goodbye.")
            break
        if not customer_message.strip():
            continue

        conversation.append({"role": "user", "content": customer_message})
        response = handle(conversation, tools, approve_refund)
        reply = response["reply"]
        print(f"Support: {reply}")
        conversation.append({"role": "assistant", "content": reply})

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
