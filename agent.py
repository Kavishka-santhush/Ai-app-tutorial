"""The agent core: one chat turn in, one answer out.

No printing, no input() — pure request/response so BOTH the CLI
(main.py) and the HTTP API (api.py) can call the same brain.
"""

import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

import db
from tools import check_order_status, create_support_ticket, search_faq

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = os.getenv("GEMINI_MODEL")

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


def chat_turn(session_id: str, user_input: str) -> dict:
    """Run one agent turn: full transcript + tools -> final reply.

    Returns {"reply": str, "tool_calls": [{"name": ..., "args": ...}, ...]}.
    """
    # Load fresh from the DB every turn: the API caller is stateless,
    # so the database (not RAM) is the single source of truth.
    history = db.load_history(session_id)

    response = client.models.generate_content(
        model=MODEL,
        contents=history + [
            {"role": "user", "parts": [{"text": user_input}]},
        ],
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            tools=[check_order_status, search_faq, create_support_ticket],
        ),
    )

    # Collect the hidden middle turns as plain data for callers to display.
    tool_calls = []
    for turn in response.automatic_function_calling_history:
        for part in turn.parts or []:
            call = getattr(part, "function_call", None)
            if call and call.name:
                tool_calls.append({"name": call.name, "args": dict(call.args or {})})

    db.save_message(session_id, "user", user_input)
    db.save_message(session_id, "model", response.text)

    return {"reply": response.text, "tool_calls": tool_calls}
