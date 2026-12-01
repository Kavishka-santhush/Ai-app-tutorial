import { useEffect, useRef, useState } from "react";

const API = "http://127.0.0.1:8000";
const SESSION_KEY = "sahana_session"; // the name of OUR key in localStorage

export default function App() {
  // Three pieces of state = the whole app. React UI = render(state),
  // so we only ever update state and the screen follows.
  const [messages, setMessages] = useState([]); // [{role, text, toolCalls}]
  const [input, setInput] = useState("");
  const [pending, setPending] = useState(false); // true while awaiting the API
  const sessionIdRef = useRef(null); // survives renders WITHOUT triggering them
  const bottomRef = useRef(null);

  // MOUNT effect (empty deps = run once when the page appears).
  // Restore last session from localStorage, then pull its history.
  useEffect(() => {
    const saved = localStorage.getItem(SESSION_KEY);
    if (!saved) return; // first ever visit — nothing to restore
    sessionIdRef.current = saved;
    fetch(`${API}/history/${saved}`)
      .then((res) => res.json())
      .then((data) =>
        setMessages(
          data.messages.map((m) => ({
            role: m.role === "model" ? "bot" : "user",
            text: m.content,
          }))
        )
      )
      .catch(() => {
        // Server down mid-restore: start clean rather than show a broken list.
        localStorage.removeItem(SESSION_KEY);
      });
  }, []);

  // Auto-scroll to the newest bubble whenever messages change.
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, pending]);

  // Immutably patch the LAST bubble — React re-renders on new references,
  // so mutating messages[last] would update data but show nothing.
  function patchLast(patchFn) {
    setMessages((prev) => {
      const next = [...prev];
      next[next.length - 1] = patchFn(next[next.length - 1]);
      return next;
    });
  }

  async function send() {
    const text = input.trim();
    if (!text || pending) return;

    // Optimistic UI: show the user's bubble immediately, don't wait for server.
    setMessages((prev) => [...prev, { role: "user", text }]);
    setInput("");
    setPending(true);

    try {
      const res = await fetch(`${API}/chat/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: text,
          session_id: sessionIdRef.current, // null on first turn -> server mints
        }),
      });
      if (!res.ok) throw new Error(`API error ${res.status}`);

      // Bot bubble appears empty, then GROWS token by token below.
      setMessages((prev) => [...prev, { role: "bot", text: "", toolCalls: [] }]);

      // EventSource can't do POST bodies, so we read the SSE stream
      // ourselves: fetch -> ReadableStream -> manual event framing.
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });

        // Network chunks ignore our event boundaries. Only consume complete
        // events (terminated by a blank line); the partial tail waits.
        let idx;
        while ((idx = buffer.indexOf("\n\n")) !== -1) {
          const rawEvent = buffer.slice(0, idx);
          buffer = buffer.slice(idx + 2);
          const dataLine = rawEvent
            .split("\n")
            .find((l) => l.startsWith("data:"));
          if (!dataLine) continue;
          const event = JSON.parse(dataLine.slice(5));

          if (event.token) {
            patchLast((m) => ({ ...m, text: m.text + event.token }));
          }
          if (event.error) throw new Error(event.error);
          if (event.done) {
            sessionIdRef.current = event.session_id;
            localStorage.setItem(SESSION_KEY, event.session_id);
            patchLast((m) => ({ ...m, toolCalls: event.tool_calls }));
          }
        }
      }
    } catch (err) {
      setMessages((prev) => {
        const last = prev[prev.length - 1];
        // If our empty bot bubble exists, fill IT with the warning;
        // only add a new bubble if the stream never started.
        if (last?.role === "bot" && !last.text) {
          const next = [...prev];
          next[next.length - 1] = { ...last, text: `⚠️ ${err.message}` };
          return next;
        }
        return [
          ...prev,
          { role: "bot", text: `⚠️ ${err.message}. Is uvicorn running?`, toolCalls: [] },
        ];
      });
    } finally {
      setPending(false);
    }
  }

  function newChat() {
    // DB rows are NEVER deleted — we just stop pointing at that session.
    localStorage.removeItem(SESSION_KEY);
    sessionIdRef.current = null;
    setMessages([]);
  }

  return (
    <div className="chat">
      <header className="chat-header">
        <div>
          <h1>Sahana</h1>
          <span>Electronics Shop Support</span>
        </div>
        <button className="new-chat" onClick={newChat}>New chat</button>
      </header>

      <div className="chat-log">
        {messages.length === 0 && (
          <p className="empty">Ask about an order, returns, or say hello 👋</p>
        )}
        {messages.map((m, i) => (
          <div key={i} className={`bubble ${m.role}`}>
            {m.toolCalls?.length > 0 && (
              <div className="tools">
                {m.toolCalls.map((t, j) => (
                  <span key={j} className="tool-badge">🔧 {t.name}</span>
                ))}
              </div>
            )}
            {m.text}
            {pending && m.role === "bot" && i === messages.length - 1 && (
              <span className="cursor">▍</span>
            )}
          </div>
        ))}
        {pending && messages.at(-1)?.role !== "bot" && (
          <div className="bubble bot typing">typing…</div>
        )}
        <div ref={bottomRef} />
      </div>

      <form
        className="chat-input"
        onSubmit={(e) => {
          e.preventDefault(); // stop the browser's old page-reload form submit
          send();
        }}
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Type a message…"
          disabled={pending}
        />
        <button type="submit" disabled={pending || !input.trim()}>
          Send
        </button>
      </form>
    </div>
  );
}
