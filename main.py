"""CLI chat loop with conversation memory + a system prompt.

Run with the venv active:  python main.py
"""

import os
import uuid

from dotenv import load_dotenv
from google import genai
from google.genai import types

import db
from tools import check_order_status, create_support_ticket, search_faq

# Read GEMINI_API_KEY / GEMINI_MODEL from the git-ignored .env file.
load_dotenv()

# One client for the whole app: it carries the API key.
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = os.getenv("GEMINI_MODEL")

# Sent above the transcript on EVERY turn. Defines who the bot is.
SYSTEM_PROMPT = """You are "Sahana", a customer support assistant for a small
online electronics shop in Sri Lanka.

Rules:
- Be helpful, polite, and concise (2-4 sentences for simple questions).
- Only discuss customer support topics: orders, delivery, returns, products.
- If asked about unrelated topics, politely decline and steer back to support.
- Never invent order details, prices, or policies you don't know.
- If you cannot resolve the problem with your tools, or the customer asks
  for a human, create a support ticket. Ask for their name if you don't know it."""

# The memory now lives in SQLite — survives restarts.
db.init_db()
# Resume the last session, or start a fresh one on first ever run.
session_id = db.latest_session_id() or uuid.uuid4().hex[:8]
history = db.load_history(session_id)

if history:
    print(f"Welcome back — resumed session {session_id} "
          f"({len(history)} messages).\n")
else:
    print(f"New session {session_id}.\n")

print("Support bot v0.3 — type 'exit' to quit, '/new' for a fresh chat.\n")

while True:
    user_input = input("you > ").strip()

    if not user_input:
        continue

    if user_input.lower() in {"exit", "quit"}:
        print("bye!")
        break

    if user_input.lower() == "/new":
        # Old rows stay in the DB (history is never destroyed) — we just
        # stop a new conversation in a new session id.
        session_id = uuid.uuid4().hex[:8]
        history = []
        print(f"Started fresh session {session_id}.\n")
        continue

    # Send the FULL transcript plus this new message.
    # tools=[...] hands our Python functions to the model: the SDK derives
    # each schema from its docstring/type hints, and when the model asks
    # for a call, the SDK executes the function and loops back automatically.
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

    # Show the hidden middle turns: the function calls the model requested
    # and the responses we fed back. This is what "agentic" looks like
    # from the inside.
    for turn in response.automatic_function_calling_history:
        for part in turn.parts or []:
            call = getattr(part, "function_call", None)
            if call and call.name:
                print(f"  🔧 tool: {call.name}({call.args})")

    # Persist BOTH sides, then mirror into the in-memory list. The list is
    # now just a cache of what's in the DB — one reload-free turn loop.
    db.save_message(session_id, "user", user_input)
    db.save_message(session_id, "model", response.text)
    history.append({"role": "user", "parts": [{"text": user_input}]})
    history.append({"role": "model", "parts": [{"text": response.text}]})

    print(f"\nbot > {response.text}\n")
