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

  async function send() {
    const text = input.trim();
    if (!text || pending) return;

    // Optimistic UI: show the user's bubble immediately, don't wait for server.
    setMessages((prev) => [...prev, { role: "user", text }]);
    setInput("");
    setPending(true);

    try {
      const res = await fetch(`${API}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: text,
          session_id: sessionIdRef.current, // null on first turn -> server mints
        }),
      });
      if (!res.ok) throw new Error(`API error ${res.status}`);
      const data = await res.json();
      sessionIdRef.current = data.session_id; // keep the handle for later turns
      localStorage.setItem(SESSION_KEY, data.session_id); // survive refresh

      setMessages((prev) => [
        ...prev,
        { role: "bot", text: data.reply, toolCalls: data.tool_calls },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: "bot", text: `⚠️ ${err.message}. Is uvicorn running?`, toolCalls: [] },
      ]);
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
          </div>
        ))}
        {pending && <div className="bubble bot typing">typing…</div>}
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
