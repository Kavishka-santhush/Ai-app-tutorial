"""Tiny persistence layer: chat history in SQLite.

SQLite is a real SQL database that lives in ONE file — no server, no
install, it's in Python's standard library. (agent.db is git-ignored;
data is never committed, only the code that creates it.)
"""

import json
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


# --- Migrations: numbered, forward-only schema steps. ---------------------
# The DB file stores its own version in SQLite's PRAGMA user_version.
# On startup we run every step AHEAD of that number, exactly once.
# RULE: never edit an old entry — only append 3, 4, 5...
MIGRATIONS = {
    1: """
    CREATE TABLE IF NOT EXISTS messages (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT NOT NULL,
        role       TEXT NOT NULL,              -- 'user' or 'model'
        content    TEXT NOT NULL,
        created_at TEXT NOT NULL               -- UTC ISO-8601
    );
    CREATE INDEX IF NOT EXISTS idx_messages_session
        ON messages (session_id, id);
    """,
    # SQL comment style (-- ) belongs INSIDE the string; here it's Python, so #.
    2: "ALTER TABLE messages ADD COLUMN tool_calls TEXT",  # JSON list, NULL for old rows
}


def init_db() -> None:
    """Create or upgrade the schema to the latest MIGRATIONS version."""
    with get_conn() as conn:
        version = conn.execute("PRAGMA user_version").fetchone()[0]
        target = max(MIGRATIONS)
        for step in range(version + 1, target + 1):
            conn.executescript(MIGRATIONS[step])
            # PRAGMA can't take a ? placeholder; `step` is our own int key,
            # never user input — safe by construction.
            conn.execute(f"PRAGMA user_version = {step}")
            print(f"db: migrated to schema v{step}")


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


def save_message(
    session_id: str, role: str, content: str, tool_calls: list | None = None
) -> None:
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO messages (session_id, role, content, created_at, tool_calls)"
            " VALUES (?, ?, ?, ?, ?)",
            (
                session_id,
                role,
                content,
                datetime.now(timezone.utc).isoformat(),
                json.dumps(tool_calls) if tool_calls else None,
            ),
        )


def get_messages(session_id: str) -> list[dict]:
    """Plain message rows for the /history API — the client's view of a
    session, separate from load_history()'s Gemini-API shape. Two consumers,
    two shapes: never force one caller's format onto another."""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT role, content, created_at, tool_calls FROM messages"
            " WHERE session_id = ? ORDER BY id",
            (session_id,),
        ).fetchall()
    return [
        {
            "role": r["role"],
            "content": r["content"],
            "created_at": r["created_at"],
            # Pre-migration rows have NULL; the API promises a list, so
            # normalize at the boundary — the client never sees None.
            "tool_calls": json.loads(r["tool_calls"]) if r["tool_calls"] else [],
        }
        for r in rows
    ]
