"""CLI chat loop against the Gemini API.

Run with the venv active:  python main.py
"""

import os

from dotenv import load_dotenv
from google import genai

# Read GEMINI_API_KEY / GEMINI_MODEL from the git-ignored .env file.
load_dotenv()

# One client for the whole app: it carries the API key.
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = os.getenv("GEMINI_MODEL")

print("Support bot v0.1 — type 'exit' to quit.\n")

while True:
    user_input = input("you > ").strip()

    # .strip() killed trailing spaces; empty Enter just loops again.
    if not user_input:
        continue

    if user_input.lower() in {"exit", "quit"}:
        print("bye!")
        break

    # NOTE: we send ONLY this one message. No history. Watch what happens.
    response = client.models.generate_content(
        model=MODEL,
        contents=user_input,
    )

    print(f"\nbot > {response.text}\n")
