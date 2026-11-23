"""CLI chat loop with conversation memory + a system prompt.

Run with the venv active:  python main.py
"""

import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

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
- Never invent order details, prices, or policies you don't know."""

# The whole "memory" of the app: one plain Python list.
# Roles are "user" and "model" (Gemini calls the AI "model", not "assistant").
history = []

print("Support bot v0.2 — type 'exit' to quit.\n")

while True:
    user_input = input("you > ").strip()

    if not user_input:
        continue

    if user_input.lower() in {"exit", "quit"}:
        print("bye!")
        break

    # Send the FULL transcript plus this new message.
    # This SDK version wants generation options inside a config object,
    # and each part must be a typed object like {"text": ...} (not a bare string).
    response = client.models.generate_content(
        model=MODEL,
        contents=history + [
            {"role": "user", "parts": [{"text": user_input}]},
        ],
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
        ),
    )

    # Both sides go into memory — this is the entire "state" of the app.
    history.append({"role": "user", "parts": [{"text": user_input}]})
    history.append({"role": "model", "parts": [{"text": response.text}]})

    print(f"\nbot > {response.text}\n")
