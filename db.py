"""Tiny persistence layer: chat history in SQLite.

SQLite is a real SQL database that lives in ONE file — no server, no
install, it's in Python's standard library. (agent.db is git-ignored;
data is never committed, only the code that creates it.)
"""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_FILE = Path(__file__).parent / "agent.db"

# We start each process with our own connection helper rather than a
# shared global — SQLite locks the file per connection.
def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_FILE)
    # Rows come back as dicts-like tuples by default; this makes
    # row["role"] work instead of row[1].
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create the schema IF it doesn't exist. Safe to call every startup."""
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role       TEXT NOT NULL,              -- 'user' or 'model'
                content    TEXT NOT NULL,
                created_at TEXT NOT NULL               -- UTC ISO-8601
            )
            """
        )
        # Index: we always fetch one session's messages in insertion order.
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_messages_session"
            " ON messages (session_id, id)"
        )


def latest_session_id() -> str | None:
    """The session the user was last talking in (most recent message)."""
    with get_conn() as conn:
        row = conn.execute(
            "SELECT session_id FROM messages ORDER BY id DESC LIMIT 1"
        ).fetchone()
    return row["session_id"] if row else None


def load_history(session_id: str) -> list[dict]:
    """Return the session's messages in the exact shape the Gemini API
    expects, so main.py can use them as its `contents` directly."""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT role, content FROM messages"
            " WHERE session_id = ? ORDER BY id",
            (session_id,),
        ).fetchall()
    return [
        {"role": r["role"], "parts": [{"text": r["content"]}]} for r in rows
    ]


def save_message(session_id: str, role: str, content: str) -> None:
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO messages (session_id, role, content, created_at)"
            " VALUES (?, ?, ?, ?)",
            (session_id, role, content, datetime.now(timezone.utc).isoformat()),
        )


def get_messages(session_id: str) -> list[dict]:
    """Plain message rows for the /history API — the client's view of a
    session, separate from load_history()'s Gemini-API shape. Two consumers,
    two shapes: never force one caller's format onto another."""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT role, content, created_at FROM messages"
            " WHERE session_id = ? ORDER BY id",
            (session_id,),
        ).fetchall()
    return [dict(r) for r in rows]
