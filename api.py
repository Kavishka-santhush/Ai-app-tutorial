"""HTTP layer: turns the agent into a web API with FastAPI.

Run (venv active):  uvicorn api:app --reload
Then open          http://127.0.0.1:8000/docs   <- free interactive docs
"""

import json
import uuid

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

import agent
import db

app = FastAPI(title="Sahana Support API")

# CORS: the browser blocks cross-origin requests (5173 -> 8000) UNLESS the
# server names the allowed origins. Exact origin only — never "*" in real apps.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


# --- Schemas: FastAPI validates incoming JSON against these classes. ---
class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    # First message of a new chat sends no session_id; we mint one and
    # return it — the client keeps it for all later messages.
    session_id: str | None = None


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    tool_calls: list[dict]


@app.get("/health")
def health() -> dict:
    """Cheap liveness probe — no API costs, no DB. Deployment will love this later."""
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    session_id = req.session_id or uuid.uuid4().hex[:8]
    result = agent.chat_turn(session_id, req.message)
    return ChatResponse(session_id=session_id, **result)


@app.get("/history/{session_id}")
def history(session_id: str) -> dict:
    """Read path param: /history/a1b2c3 -> that session's messages.
    Unknown session returns an empty list, not an error — a brand-new
    client legitimately has no history yet."""
    return {"messages": db.get_messages(session_id)}


@app.post("/chat/stream")
def chat_stream(req: ChatRequest) -> StreamingResponse:
    """SSE version of /chat: one `data: {json}` event per token, then a
    final `done` event. The generator below is consumed lazily — each
    yield flushes to the client immediately."""
    session_id = req.session_id or uuid.uuid4().hex[:8]

    def event_feed():
        try:
            for event in agent.chat_turn_stream(session_id, req.message):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        except Exception as exc:  # mid-stream failure: report as an event
            yield f"data: {json.dumps({'error': str(exc)})}\n\n"

    return StreamingResponse(
        event_feed(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
