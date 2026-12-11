const API_BASE = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000"
).replace(/\/$/, "");

async function request(path, { token, ...options } = {}) {
  const headers = {
    ...(options.body ? { "Content-Type": "application/json" } : {}),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...options.headers
  };

  let response;

  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers
    });
  } catch {
    throw new Error(
      "Cannot connect to the API. Check that FastAPI is running at " + API_BASE
    );
  }

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    const detail =
      data.detail ||
      data.message ||
      `Request failed (${response.status})`;

    throw new Error(
      typeof detail === "string" ? detail : JSON.stringify(detail)
    );
  }

  return data;
}


// ----------------------------------
// STREAMING API
// ----------------------------------

async function streamRequest(path, { token, body, onToken } = {}) {
  let response;

  try {
    response = await fetch(`${API_BASE}${path}`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
        Accept: "text/event-stream"
      },
      body: JSON.stringify(body)
    });
  } catch {
    throw new Error(
      "Cannot connect to the API. Check that FastAPI is running at " + API_BASE
    );
  }

  if (!response.ok) {
    const data = await response.json().catch(() => ({}));

    const detail =
      data.detail ||
      data.message ||
      `Request failed (${response.status})`;

    throw new Error(
      typeof detail === "string" ? detail : JSON.stringify(detail)
    );
  }

  if (!response.body) {
    throw new Error("Streaming is not supported by this browser.");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();

  let buffer = "";
  let completed = false;

  function processEvent(rawEvent) {
    if (!rawEvent.trim()) return;

    let eventName = "";
    const dataLines = [];

    for (const line of rawEvent.split(/\r?\n/)) {
      if (line.startsWith("event:")) {
        eventName = line.slice(6).trim();
      } else if (line.startsWith("data:")) {
        dataLines.push(line.slice(5).trim());
      }
    }

    if (!dataLines.length) return;

    const rawData = dataLines.join("\n");

    if (rawData === "[DONE]") {
      completed = true;
      return;
    }

    let payload;

    try {
      payload = JSON.parse(rawData);
    } catch {
      payload = rawData;
    }

    const type =
      typeof payload === "object" && payload !== null
        ? payload.type || payload.event || eventName
        : eventName;

    if (type === "error") {
      const message =
        typeof payload === "object"
          ? payload.message || payload.detail || "Streaming failed."
          : payload;

      throw new Error(message);
    }

    if (type === "done") {
      completed = true;
      return;
    }

    if (type === "token" || eventName === "token") {
      const content =
        typeof payload === "string"
          ? payload
          : payload.content ?? payload.token ?? payload.text ?? "";

      if (content) onToken?.(content);
    }
  }

  try {
    while (true) {
      const { value, done } = await reader.read();

      if (done) {
        buffer += decoder.decode();
        break;
      }

      buffer += decoder.decode(value, { stream: true });

      const events = buffer.split(/\r?\n\r?\n/);
      buffer = events.pop() || "";

      for (const event of events) {
        processEvent(event);
      }
    }

    if (buffer.trim()) {
      processEvent(buffer);
    }

    if (!completed) {
      // A cleanly closed SSE connection can also indicate completion.
      // The server's final event is preferred when available.
    }
  } catch (error) {
    await reader.cancel().catch(() => {});
    throw error;
  } finally {
    reader.releaseLock();
  }
}


// ----------------------------------
// API METHODS
// ----------------------------------

export const api = {
  register: (email, password) =>
    request("/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, password })
    }),

  login: (email, password) =>
    request("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password })
    }),

  me: (token) =>
    request("/auth/me", { token }),

  createSession: (token) =>
    request("/sessions", {
      method: "POST",
      token
    }),

  sessions: (token) =>
    request("/sessions", { token }),

  deleteSession: (token, sessionId) =>
    request(`/sessions/${encodeURIComponent(sessionId)}`, {
      method: "DELETE",
      token
    }),

  chat: (token, session_id, message) =>
    request("/chat", {
      method: "POST",
      token,
      body: JSON.stringify({ session_id, message })
    }),

  chatStream: (token, session_id, message, onToken) =>
    streamRequest("/chat/stream", {
      token,
      body: { session_id, message },
      onToken
    }),

  history: (token, sessionId) =>
    request(`/history/${encodeURIComponent(sessionId)}`, { token }),

  clearHistory: (token, session_id) =>
    request("/history", {
      method: "DELETE",
      token,
      body: JSON.stringify({ session_id })
    })
};