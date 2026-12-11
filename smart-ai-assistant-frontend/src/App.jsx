import { useEffect, useRef, useState } from "react";
import {
  Bot, MessageSquare, Plus, Send, LogOut, Trash2, Sparkles,
  Menu, X, UserRound, LockKeyhole, Mail, AlertCircle, LoaderCircle,
  PanelLeftClose, PanelLeftOpen
} from "lucide-react";
import { api } from "./api";

const TOKEN_KEY = "saa_access_token";
const SESSION_KEY = "saa_session_id";

// ----------------------------------
// AUTH SCREEN
// ----------------------------------

function AuthScreen({ onAuthenticated }) {
  const [mode, setMode] = useState("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(event) {
    event.preventDefault();

    setError("");
    setBusy(true);

    try {
      if (mode === "register") {
        await api.register(email, password);
      }

      const result = await api.login(email, password);

      localStorage.setItem(TOKEN_KEY, result.access_token);

      onAuthenticated(result.access_token, result.user);

    } catch (err) {
      setError(err.message);

    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="auth-page">
      <div className="auth-glow glow-one" />
      <div className="auth-glow glow-two" />

      <section className="auth-card">
        <div className="brand-mark large">
          <Bot size={28} />
        </div>

        <div className="eyebrow">YOUR AI WORKSPACE</div>

        <h1>Smart AI Assistant</h1>

        <p className="auth-subtitle">
          A smarter space to think, build and get things done.
        </p>

        <div className="auth-tabs">
          <button
            className={mode === "login" ? "active" : ""}
            onClick={() => {
              setMode("login");
              setError("");
            }}
          >
            Sign in
          </button>

          <button
            className={mode === "register" ? "active" : ""}
            onClick={() => {
              setMode("register");
              setError("");
            }}
          >
            Create account
          </button>
        </div>

        <form onSubmit={submit} className="auth-form">
          <label>Email address</label>

          <div className="input-wrap">
            <Mail size={17} />

            <input
              type="email"
              value={email}
              onChange={e => setEmail(e.target.value)}
              placeholder="you@example.com"
              required
              autoComplete="email"
            />
          </div>

          <label>Password</label>

          <div className="input-wrap">
            <LockKeyhole size={17} />

            <input
              type="password"
              value={password}
              onChange={e => setPassword(e.target.value)}
              placeholder="At least 8 characters"
              minLength={mode === "register" ? 8 : 1}
              required
              autoComplete={
                mode === "login"
                  ? "current-password"
                  : "new-password"
              }
            />
          </div>

          {error && (
            <div className="error-box">
              <AlertCircle size={16} />
              {error}
            </div>
          )}

          <button className="primary-btn auth-submit" disabled={busy}>
            {busy && <LoaderCircle className="spin" size={18} />}

            {busy
              ? "Please wait..."
              : mode === "login"
                ? "Sign in"
                : "Create account"}
          </button>
        </form>

        <p className="secure-note">
          <LockKeyhole size={13} />
          Your conversations are protected by your account.
        </p>
      </section>

      <div className="auth-footer">
        Built for focused thinking <span>·</span> Powered by AI
      </div>
    </main>
  );
}


// ----------------------------------
// MESSAGE BUBBLE
// ----------------------------------

function MessageBubble({ message }) {
  const isUser =
    message.role === "human" ||
    message.role === "user";

  return (
    <div className={`message-row ${isUser ? "user-row" : "assistant-row"}`}>
      {!isUser && (
        <div className="avatar assistant-avatar">
          <Bot size={18} />
        </div>
      )}

      <div
        className={`message-bubble ${
          isUser ? "user-bubble" : "assistant-bubble"
        }`}
      >
        {!isUser && (
          <div className="message-label">
            ASSISTANT
          </div>
        )}

        <div className="message-content">
          {message.content}
        </div>
      </div>

      {isUser && (
        <div className="avatar user-avatar">
          <UserRound size={17} />
        </div>
      )}
    </div>
  );
}


// ----------------------------------
// MAIN APP
// ----------------------------------

export default function App() {
  const [token, setToken] = useState(
    localStorage.getItem(TOKEN_KEY) || ""
  );

  const [user, setUser] = useState(null);

  const [sessionId, setSessionId] = useState(
    localStorage.getItem(SESSION_KEY) || ""
  );

  const [messages, setMessages] = useState([]);
  const [sessions, setSessions] = useState([]);

  const [loadingSessions, setLoadingSessions] = useState(false);

  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);

  const [initializing, setInitializing] = useState(
    Boolean(localStorage.getItem(TOKEN_KEY))
  );

  const [error, setError] = useState("");

  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [mobileSidebar, setMobileSidebar] = useState(false);

  const endRef = useRef(null);
  const inputRef = useRef(null);

  // ----------------------------------
  // AUTO SCROLL
  // ----------------------------------

  useEffect(() => {
    endRef.current?.scrollIntoView({
      behavior: "smooth"
    });
  }, [messages, busy]);

  // ----------------------------------
  // REFRESH SESSIONS
  // ----------------------------------

  async function refreshSessions(authToken = token) {
    if (!authToken) return [];

    setLoadingSessions(true);

    try {
      const result = await api.sessions(authToken);

      const items = result.sessions || [];

      setSessions(items);

      return items;

    } finally {
      setLoadingSessions(false);
    }
  }

  // ----------------------------------
  // INITIAL AUTHENTICATION
  // ----------------------------------

  useEffect(() => {
    if (!token) {
      setInitializing(false);
      return;
    }

    let alive = true;

    (async () => {
      try {
        const me = await api.me(token);

        if (!alive) return;

        setUser(me.user);

        const sessionResult = await api.sessions(token);

        if (!alive) return;

        const items = sessionResult.sessions || [];

        setSessions(items);

        const savedSession = localStorage.getItem(SESSION_KEY);

        const selected =
          items.find(item => item.session_id === savedSession) ||
          items[0];

        if (selected) {
          const history = await api.history(
            token,
            selected.session_id
          );

          if (!alive) return;

          setSessionId(selected.session_id);

          localStorage.setItem(
            SESSION_KEY,
            selected.session_id
          );

          setMessages(
            (history.history || []).map(m => ({
              role: m.role,
              content: m.content
            }))
          );

        } else {
          setSessionId("");
          setMessages([]);

          localStorage.removeItem(SESSION_KEY);
        }

      } catch (err) {
        if (!alive) return;

        if (
          String(err.message).includes("401") ||
          String(err.message).toLowerCase().includes("token")
        ) {
          localStorage.removeItem(TOKEN_KEY);
          localStorage.removeItem(SESSION_KEY);

          setToken("");
          setUser(null);

        } else {
          setError(err.message);
        }

      } finally {
        if (alive) {
          setInitializing(false);
        }
      }
    })();

    return () => {
      alive = false;
    };

  }, [token]);

  // ----------------------------------
  // OPEN CONVERSATION
  // ----------------------------------

  async function openConversation(id) {
    if (!id || busy) return;

    setError("");
    setBusy(true);

    try {
      const result = await api.history(token, id);

      setSessionId(id);

      localStorage.setItem(SESSION_KEY, id);

      setMessages(
        (result.history || []).map(m => ({
          role: m.role,
          content: m.content
        }))
      );

      setMobileSidebar(false);

    } catch (err) {
      setError(err.message);

    } finally {
      setBusy(false);
    }
  }

  // ----------------------------------
  // START NEW CHAT
  // ----------------------------------

  async function startNewChat() {
    setError("");
    setBusy(true);

    try {
      const result = await api.createSession(token);

      setSessionId(result.session_id);

      localStorage.setItem(
        SESSION_KEY,
        result.session_id
      );

      setMessages([]);

      await refreshSessions(token);

      setMobileSidebar(false);

      inputRef.current?.focus();

    } catch (err) {
      setError(err.message);

    } finally {
      setBusy(false);
    }
  }

  // ----------------------------------
  // STREAMING CHAT
  // ----------------------------------

  async function sendMessage(event) {
    event.preventDefault();

    const text = input.trim();

    if (!text || busy) return;

    setError("");
    setBusy(true);
    setInput("");

    let activeSession = sessionId;
    let assistantMessageAdded = false;

    try {
      // Create session if required.
      if (!activeSession) {
        const created = await api.createSession(token);

        activeSession = created.session_id;

        setSessionId(activeSession);

        localStorage.setItem(
          SESSION_KEY,
          activeSession
        );
      }

      // Add user message and empty assistant placeholder.
      setMessages(prev => [
        ...prev,
        {
          role: "human",
          content: text
        },
        {
          role: "ai",
          content: ""
        }
      ]);

      assistantMessageAdded = true;

      // Call streaming endpoint.
      await api.chatStream(
        token,
        activeSession,
        text,

        // This callback executes whenever a new token arrives.
        (tokenChunk) => {
          setMessages(prev => {
            const updated = [...prev];

            const lastIndex = updated.length - 1;

            if (
              lastIndex >= 0 &&
              updated[lastIndex].role === "ai"
            ) {
              updated[lastIndex] = {
                ...updated[lastIndex],
                content:
                  updated[lastIndex].content + tokenChunk
              };
            }

            return updated;
          });
        }
      );

      // Update sidebar after streaming completes.
      await refreshSessions(token);

    } catch (err) {
      setError(err.message);

      // Remove incomplete assistant response.
      if (assistantMessageAdded) {
        setMessages(prev => {
          const updated = [...prev];

          if (
            updated.length > 0 &&
            updated[updated.length - 1].role === "ai"
          ) {
            updated.pop();
          }

          return updated;
        });
      }

      // Preserve user input for retry.
      setInput(text);

    } finally {
      setBusy(false);

      inputRef.current?.focus();
    }
  }

  // ----------------------------------
  // DELETE CONVERSATION
  // ----------------------------------

  async function deleteConversation(id) {
    if (!id || busy) return;

    if (
      !window.confirm(
        "Delete this conversation permanently?"
      )
    ) {
      return;
    }

    setBusy(true);
    setError("");

    try {
      await api.deleteSession(token, id);

      const remaining = await refreshSessions(token);

      if (sessionId === id) {
        if (remaining.length) {
          const next = remaining[0];

          const history = await api.history(
            token,
            next.session_id
          );

          setSessionId(next.session_id);

          localStorage.setItem(
            SESSION_KEY,
            next.session_id
          );

          setMessages(
            (history.history || []).map(m => ({
              role: m.role,
              content: m.content
            }))
          );

        } else {
          setSessionId("");

          localStorage.removeItem(SESSION_KEY);

          setMessages([]);
        }
      }

    } catch (err) {
      setError(err.message);

    } finally {
      setBusy(false);
    }
  }

  // ----------------------------------
  // CLEAR CURRENT CONVERSATION
  // ----------------------------------

  async function clearConversation() {
    if (!sessionId || busy) return;

    if (
      !window.confirm(
        "Clear all messages in this conversation?"
      )
    ) {
      return;
    }

    setBusy(true);
    setError("");

    try {
      await api.clearHistory(token, sessionId);

      setMessages([]);

      await refreshSessions(token);

    } catch (err) {
      setError(err.message);

    } finally {
      setBusy(false);
    }
  }

  // ----------------------------------
  // CLEAR ALL CONVERSATIONS
  // ----------------------------------

  async function clearAllConversations() {
    if (busy || sessions.length === 0) return;

    const confirmed = window.confirm(
      `Permanently delete all ${sessions.length} conversations and their messages? This action cannot be undone.`
    );

    if (!confirmed) return;

    setBusy(true);
    setError("");

    try {
      for (const item of sessions) {
        await api.deleteSession(
          token,
          item.session_id
        );
      }

      setSessions([]);
      setSessionId("");
      setMessages([]);

      localStorage.removeItem(SESSION_KEY);

    } catch (err) {
      try {
        const remaining = await refreshSessions(token);

        if (
          !remaining.some(
            item => item.session_id === sessionId
          )
        ) {
          const next = remaining[0];

          if (next) {
            const history = await api.history(
              token,
              next.session_id
            );

            setSessionId(next.session_id);

            localStorage.setItem(
              SESSION_KEY,
              next.session_id
            );

            setMessages(
              (history.history || []).map(m => ({
                role: m.role,
                content: m.content
              }))
            );

          } else {
            setSessionId("");

            localStorage.removeItem(SESSION_KEY);

            setMessages([]);
          }
        }

      } catch {
        // Preserve the original error.
      }

      setError(
        `Could not delete every conversation: ${err.message}`
      );

    } finally {
      setBusy(false);
    }
  }

  // ----------------------------------
  // LOGOUT
  // ----------------------------------

  function logout() {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(SESSION_KEY);

    setToken("");
    setUser(null);
    setSessionId("");

    setMessages([]);
    setSessions([]);
    setInput("");
    setError("");
  }

  // ----------------------------------
  // LOADING SCREEN
  // ----------------------------------

  if (initializing) {
    return (
      <div className="loading-screen">
        <LoaderCircle className="spin" size={28} />
        <span>Loading your workspace...</span>
      </div>
    );
  }

  // ----------------------------------
  // AUTH SCREEN
  // ----------------------------------

  if (!token || !user) {
    return (
      <AuthScreen
        onAuthenticated={(newToken, newUser) => {
          setToken(newToken);
          setUser(newUser);
          setInitializing(false);
        }}
      />
    );
  }

  // ----------------------------------
  // MAIN UI
  // ----------------------------------

  const lastMessage = messages[messages.length - 1];

  const waitingForFirstToken =
    busy &&
    lastMessage?.role === "ai" &&
    lastMessage?.content === "";

  return (
    <div className="app-shell">

      {/* SIDEBAR */}

      <aside
        className={`sidebar ${
          sidebarOpen
            ? "sidebar-open"
            : "sidebar-collapsed"
        } ${mobileSidebar ? "mobile-visible" : ""}`}
      >
        <div className="sidebar-top">

          <div
            className="brand"
            onClick={() => {
              if (!sidebarOpen) setSidebarOpen(true);
            }}
            title={
              !sidebarOpen
                ? "Expand sidebar"
                : "Smart AI Assistant"
            }
            style={{
              cursor: !sidebarOpen
                ? "pointer"
                : "default"
            }}
          >
            <div className="brand-mark">
              <Bot size={22} />
            </div>

            {sidebarOpen && (
              <div className="brand-name">
                Smart<span>AI</span>
              </div>
            )}
          </div>

          <button
            className="icon-btn sidebar-toggle"
            onClick={() => setSidebarOpen(v => !v)}
            title="Toggle sidebar"
          >
            {sidebarOpen
              ? <PanelLeftClose size={18} />
              : <PanelLeftOpen size={18} />}
          </button>

          <button
            className="icon-btn mobile-close"
            onClick={() => setMobileSidebar(false)}
          >
            <X size={18} />
          </button>
        </div>

        <button
          className="new-chat-btn"
          onClick={startNewChat}
          disabled={busy}
        >
          <Plus size={18} />

          {sidebarOpen && "New conversation"}
        </button>

        {sidebarOpen && (
          <div className="conversation-history">

            <div className="sidebar-section-label">
              <span>RECENT CHATS</span>

              <div className="history-actions">

                {loadingSessions && (
                  <LoaderCircle
                    className="spin"
                    size={12}
                  />
                )}

                <button
                  className="clear-all-btn"
                  onClick={clearAllConversations}
                  disabled={
                    busy || sessions.length === 0
                  }
                  title="Delete all conversations"
                  aria-label="Delete all conversations"
                >
                  <Trash2 size={12} />
                  <span>Clear all</span>
                </button>

              </div>
            </div>

            {sessions.length === 0 ? (
              <div className="sidebar-hint">
                Your conversations will appear here after you start chatting.
              </div>
            ) : (
              <div className="conversation-list">

                {sessions.map(item => (
                  <div
                    className={`conversation-item ${
                      sessionId === item.session_id
                        ? "active"
                        : ""
                    }`}
                    key={item.session_id}
                  >
                    <button
                      className="conversation-select"
                      onClick={() =>
                        openConversation(item.session_id)
                      }
                      disabled={busy}
                      title={item.title || "New chat"}
                    >
                      <MessageSquare size={15} />

                      <span>
                        {item.title || "New chat"}
                      </span>
                    </button>

                    <button
                      className="conversation-delete"
                      onClick={() =>
                        deleteConversation(item.session_id)
                      }
                      disabled={busy}
                      title="Delete conversation"
                      aria-label="Delete conversation"
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>
                ))}

              </div>
            )}

          </div>
        )}

        {/* SIDEBAR BOTTOM */}

        <div className="sidebar-bottom">

          <div className="user-card">
            <div className="user-avatar avatar">
              <UserRound size={17} />
            </div>

            {sidebarOpen && (
              <div className="user-meta">
                <strong>{user.email}</strong>
                <span>Signed in</span>
              </div>
            )}
          </div>

          <button
            className="logout-btn"
            onClick={logout}
          >
            <LogOut size={17} />

            {sidebarOpen && "Sign out"}
          </button>

        </div>
      </aside>

      {/* MOBILE OVERLAY */}

      {mobileSidebar && (
        <button
          className="mobile-scrim"
          onClick={() => setMobileSidebar(false)}
          aria-label="Close menu"
        />
      )}

      {/* MAIN PANEL */}

      <main className="main-panel">

        {/* TOPBAR */}

        <header className="topbar">

          <div className="topbar-left">

            <button
              className="icon-btn mobile-menu"
              onClick={() => setMobileSidebar(true)}
            >
              <Menu size={20} />
            </button>

            <div className="status-indicator" />

            <span className="topbar-title">
              AI Assistant
            </span>

            <span className="topbar-badge">
              BETA
            </span>

          </div>

          <div className="topbar-right">

            <span className="secure-label">
              <LockKeyhole size={13} />
              Private workspace
            </span>

            {sessionId && (
              <button
                className="icon-btn danger-icon"
                title="Clear conversation"
                onClick={clearConversation}
                disabled={busy}
              >
                <Trash2 size={17} />
              </button>
            )}

          </div>
        </header>

        {/* CHAT AREA */}

        <section
          className={`chat-area ${
            messages.length ? "has-messages" : ""
          }`}
        >

          {messages.length === 0 ? (

            <div className="welcome">

              <div className="welcome-icon">
                <Sparkles size={25} />
              </div>

              <div className="eyebrow">
                SMART AI ASSISTANT
              </div>

              <h1>
                What can I help you
                <br />
                <span>work through today?</span>
              </h1>

              <p>
                Ask a question, explore an idea, or get help building something.
              </p>

              <div className="suggestion-grid">

                {[
                  [
                    "Explain a concept",
                    "Explain RAG with a simple example."
                  ],
                  [
                    "Help me code",
                    "Help me design a clean Python project structure."
                  ],
                  [
                    "Think it through",
                    "Help me break a complex task into steps."
                  ]
                ].map(([title, prompt]) => (
                  <button
                    className="suggestion-card"
                    key={title}
                    onClick={() => {
                      setInput(prompt);
                      inputRef.current?.focus();
                    }}
                  >
                    <span>{title}</span>
                    <p>{prompt}</p>
                  </button>
                ))}

              </div>
            </div>

          ) : (

            <div className="messages-list">

              {messages.map((message, index) => (
                <MessageBubble
                  key={index}
                  message={message}
                />
              ))}

              {/* SHOW INDICATOR UNTIL FIRST TOKEN */}

              {waitingForFirstToken && (
                <div className="message-row assistant-row">

                  <div className="avatar assistant-avatar">
                    <Bot size={18} />
                  </div>

                  <div className="typing-bubble">
                    <span />
                    <span />
                    <span />
                  </div>

                </div>
              )}

              <div ref={endRef} />

            </div>
          )}

          {/* ERROR */}

          {error && (
            <div className="chat-error">
              <AlertCircle size={16} />

              {error}

              <button onClick={() => setError("")}>
                <X size={14} />
              </button>
            </div>
          )}

        </section>

        {/* MESSAGE COMPOSER */}

        <footer className="composer-wrap">

          <form
            className="composer"
            onSubmit={sendMessage}
          >

            <textarea
              ref={inputRef}
              value={input}
              onChange={e => setInput(e.target.value)}
              onKeyDown={e => {
                if (
                  e.key === "Enter" &&
                  !e.shiftKey
                ) {
                  e.preventDefault();
                  sendMessage(e);
                }
              }}
              placeholder="Message your assistant..."
              rows={1}
              maxLength={10000}
              disabled={busy}
            />

            <button
              className="send-btn"
              type="submit"
              disabled={!input.trim() || busy}
              aria-label="Send message"
            >
              {busy
                ? <LoaderCircle className="spin" size={18} />
                : <Send size={18} />}
            </button>

          </form>

          <div className="composer-caption">
            Enter to send · Shift + Enter for a new line
          </div>

        </footer>

      </main>
    </div>
  );
}