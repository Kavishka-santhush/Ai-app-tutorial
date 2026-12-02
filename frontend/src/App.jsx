import { useEffect, useRef, useState } from "react";
import { fetchEventSource } from "@microsoft/fetch-event-source";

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
            toolCalls: m.tool_calls, // now stored per-message since schema v2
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
      // The library handles POST + SSE parsing (chunks, framing, decoding).
      // We only say what to DO when events arrive — pure callbacks.
      await fetchEventSource(`${API}/chat/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: text,
          session_id: sessionIdRef.current, // null on first turn -> server mints
        }),
        openWhenHidden: true, // keep streaming if the tab is backgrounded

        onopen: async (res) => {
          if (!res.ok) throw new Error(`API error ${res.status}`);
          // Bot bubble appears empty, then onmessage GROWS it.
          setMessages((prev) => [...prev, { role: "bot", text: "", toolCalls: [] }]);
        },

        onmessage: (ev) => {
          const event = JSON.parse(ev.data); // one line per event, pre-split
          if (event.token) {
            patchLast((m) => ({ ...m, text: m.text + event.token }));
          }
          if (event.done) {
            sessionIdRef.current = event.session_id;
            localStorage.setItem(SESSION_KEY, event.session_id);
            patchLast((m) => ({ ...m, toolCalls: event.tool_calls }));
          }
          if (event.error) throw new Error(event.error);
        },

        // Rethrow = tell the library NOT to auto-reconnect. A chat POST
        // must never be silently re-sent (double replies, double costs).
        onerror: (err) => {
          throw err;
        },
      });
    } catch (err) {
      setMessages((prev) => {
        const last = prev[prev.length - 1];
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
