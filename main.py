"""CLI frontend for the agent (now just a thin shell around agent.chat_turn).

Run with the venv active:  python main.py
"""

import uuid

import agent
import db

session_id = db.latest_session_id() or uuid.uuid4().hex[:8]
count = len(db.load_history(session_id))
print(f"Session {session_id} ({count} messages loaded).")
print("Support bot v0.4 — type 'exit' to quit, '/new' for a fresh chat.\n")

while True:
    user_input = input("you > ").strip()
    if not user_input:
        continue
    if user_input.lower() in {"exit", "quit"}:
        print("bye!")
        break
    if user_input.lower() == "/new":
        session_id = uuid.uuid4().hex[:8]
        print(f"Started fresh session {session_id}.\n")
        continue

    result = agent.chat_turn(session_id, user_input)

    for call in result["tool_calls"]:
        print(f"  🔧 tool: {call['name']}({call['args']})")
    print(f"\nbot > {result['reply']}\n")
