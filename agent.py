"""The agent core: one chat turn in, one answer out.

Provider-agnostic: all LLM specifics live in providers.py; this module
only orchestrates history, persistence and the event protocol that
main.py (CLI) and api.py (HTTP) consume.
"""

import os

from dotenv import load_dotenv

import db
from providers import build_provider
from tools import TOOL_SPECS

load_dotenv()

SYSTEM_PROMPT = """You are "Sahana", a customer support assistant for a small
online electronics shop in Sri Lanka.

Rules:
- Be helpful, polite, and concise (2-4 sentences for simple questions).
- Only discuss customer support topics: orders, delivery, returns, products.
- If asked about unrelated topics, politely decline and steer back to support.
- Never invent order details, prices, or policies you don't know.
- If you cannot resolve the problem with your tools, or the customer asks
  for a human, create a support ticket. Ask for their name if you don't know it."""

db.init_db()
provider = build_provider()
print(f"agent: provider={provider.name} model={provider.model}")


def chat_turn_stream(session_id: str, user_input: str):
    """Generator: yields {"token": ...} as text arrives, then a final
    {"done": True, "session_id": ..., "tool_calls": [...]} event.
    Persistence happens here at the END — streaming changes delivery,
    not the source of truth."""
    history = db.get_messages(session_id)  # plain rows: role/content

    done_event = None
    for event in provider.stream_turn(
        SYSTEM_PROMPT, history, user_input, TOOL_SPECS
    ):
        if event["type"] == "token":
            yield {"token": event["text"]}
        elif event["type"] == "done":
            done_event = event

    reply = done_event["text"] if done_event else ""
    tool_calls = done_event["tool_calls"] if done_event else []

    if reply:
        db.save_message(session_id, "user", user_input)
        db.save_message(session_id, "model", reply, tool_calls=tool_calls)

    yield {"done": True, "session_id": session_id, "tool_calls": tool_calls}


def chat_turn(session_id: str, user_input: str) -> dict:
    """Non-streaming facade (used by POST /chat and the CLI): drains the
    stream and returns {"reply", "tool_calls"} — same contract as before,
    so api.py and main.py needed ZERO changes for this refactor."""
    pieces = []
    tool_calls = []
    for event in chat_turn_stream(session_id, user_input):
        if "token" in event:
            pieces.append(event["token"])
        if event.get("done"):
            tool_calls = event["tool_calls"]
    return {"reply": "".join(pieces), "tool_calls": tool_calls}
