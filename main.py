"""First raw call to the Gemini API.

Run with the venv active:  python main.py
"""

import os

from dotenv import load_dotenv
from google import genai

# Read GEMINI_API_KEY / GEMINI_MODEL from the git-ignored .env file.
load_dotenv()

# One client for the whole app: it carries the API key.
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

response = client.models.generate_content(
    model=os.getenv("GEMINI_MODEL"),
    contents="Explain in one sentence what an AI agent is.",
)

print(response.text)
