"""Diagnostic: list Gemini models available to YOUR key.

Run:  python list_models.py
"""

import os

from dotenv import load_dotenv
from google import genai

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

for model in client.models.list():
    # model.name looks like "models/gemini-3.8-flash"
    if "gemini" in model.name:
        print(model.name)
