# Smart AI Assistant

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-API-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=20232A)
![Vite](https://img.shields.io/badge/Vite-Frontend-646CFF?logo=vite&logoColor=white)
![Groq](https://img.shields.io/badge/Groq-LLM-F55036)
![LangChain](https://img.shields.io/badge/LangChain-Orchestration-1C3C3C)
![SQLite](https://img.shields.io/badge/SQLite-Storage-003B57?logo=sqlite&logoColor=white)

Smart AI Assistant is a full-stack, conversational AI application built with FastAPI, React, LangChain, and Groq. It provides account-based chat, persistent conversations, real-time streamed responses, conversation memory with summarization, and tool calling for calculations and Wikipedia research.

> This project demonstrates a practical production-oriented GenAI architecture. It is suitable for local development and portfolio use; some infrastructure components, such as SQLite and an in-process rate limiter, should be replaced or externalized for a horizontally scaled deployment.

## Table of Contents

- [Features](#features)
- [Architecture](#architecture)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [API Reference](#api-reference)
- [Getting Started](#getting-started)
- [Configuration](#configuration)
- [Running the Application](#running-the-application)
- [Tool Calling](#tool-calling)
- [Conversation Memory](#conversation-memory)
- [Evaluation](#evaluation)
- [Security and Reliability](#security-and-reliability)
- [Production Concepts Implemented](#production-concepts-implemented)
- [Known Production Limitations](#known-production-limitations)
- [Future Improvements](#future-improvements)

## Features

- Email/password registration and login
- JWT bearer authentication
- User-owned, persistent conversation sessions
- Normal JSON chat and Server-Sent Events (SSE) streaming
- Asynchronous tool calling with bounded execution rounds
- Safe arithmetic calculator
- Wikipedia search with source URLs
- SQLite-backed conversation history and summaries
- Automatic token-budget management
- Session-level request locking
- Per-IP API rate limiting
- Request size limits and security headers
- Rotating file logs
- React/Vite responsive chat interface
- Evaluation utilities for answers, tools, LLM judging, and reports
- CLI chat entry point

## Architecture

```mermaid
flowchart LR
    U[User] --> F[React + Vite Frontend]
    F -->|Bearer JWT / JSON or SSE| A[FastAPI Backend]
    A -->|Authentication| AUTH[Auth Service]
    AUTH --> AD[(SQLite: users and sessions)]
    A -->|Chat request| C[Chat Service]
    C -->|Conversation history| M[Conversation Manager]
    M --> CD[(SQLite: messages and summaries)]
    C -->|Prompt + context| L[Groq Chat Model]
    C -->|Tool calls| T[Tool Executor]
    T --> CALC[Safe Calculator]
    T --> WIKI[Wikipedia API]
    L --> C
```

The backend separates the HTTP layer, chat orchestration, authentication, memory, and tool execution:

- `api/` owns routes, authentication, middleware, and request hardening.
- `app/` owns chat orchestration, model integration, memory, prompts, tools, and logging.
- `smart-ai-assistant-frontend/` provides the browser interface.
- `evaluation/` contains response and tool-quality evaluation utilities.
- `tests/` contains unit and integration-style tests.

## Technology Stack

| Area | Technology |
|---|---|
| Backend API | FastAPI, Uvicorn |
| Frontend | React 18, Vite |
| LLM provider | Groq |
| LLM framework | LangChain |
| Authentication | PyJWT, pwdlib/Argon2 |
| Persistent storage | SQLite |
| Token counting | tiktoken |
| HTTP tools | requests |
| Streaming | Server-Sent Events |
| Logging | Python logging with rotating files |
| Testing | pytest, pytest-asyncio |

## Project Structure

```text
.
├── api/
│   ├── auth_service.py       # Registration, password hashing, JWT, user sessions
│   ├── main.py               # FastAPI routes and middleware
│   ├── middleware.py         # Security, request logging, and body-size middleware
│   ├── rate_limiter.py       # In-process sliding-window rate limiter
│   └── security.py           # Bearer-token authentication dependency
├── app/
│   ├── chat_service.py       # LLM orchestration, streaming, and tool rounds
│   ├── config.py             # Groq environment configuration
│   ├── memory.py             # SQLite conversation memory and summarization
│   ├── tool_executor.py      # Tool argument validation and concurrent execution
│   └── tools/                # Calculator and Wikipedia tools
├── data/
│   ├── auth.db               # Users and conversation ownership
│   └── conversations.db      # Chat history and summaries
├── evaluation/
│   ├── answer_evaluator.py   # Precision, recall, and F1 calculations
│   ├── llm_judge.py          # LLM-assisted evaluation
│   └── report_generator.py   # Evaluation report generation
├── logs/
│   └── app.log               # Rotating application logs
├── smart-ai-assistant-frontend/
│   ├── src/App.jsx           # Authentication and chat interface
│   ├── src/api.js            # API and SSE client
│   └── src/styles.css        # Application styles
├── tests/                    # pytest unit tests
├── main.py                   # Interactive CLI entry point
└── requirements.txt          # Backend dependencies
```

## API Reference

All chat, history, and session endpoints require:

```http
Authorization: Bearer <access_token>
```

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/health` | Health and application status |
| `POST` | `/auth/register` | Create an account |
| `POST` | `/auth/login` | Authenticate and receive a JWT |
| `GET` | `/auth/me` | Return the authenticated user |
| `POST` | `/sessions` | Create a conversation session |
| `GET` | `/sessions` | List the user's conversation sessions |
| `DELETE` | `/sessions/{session_id}` | Delete a user-owned session |
| `POST` | `/chat` | Generate a complete chat response |
| `POST` | `/chat/stream` | Stream a response using SSE |
| `GET` | `/history/{session_id}` | Retrieve conversation history |
| `DELETE` | `/history` | Clear conversation history |

### Chat request

```json
{
  "session_id": "your-session-id",
  "message": "What is 25 multiplied by 40?"
}
```

### Registration request

```json
{
  "email": "you@example.com",
  "password": "a-strong-password"
}
```

### SSE event format

The streaming endpoint emits JSON payloads using Server-Sent Events:

```text
data: {"type":"token","content":"25"}

data: {"type":"done","session_id":"your-session-id"}
```

## Getting Started

### Prerequisites

- Python 3.10 or later
- Node.js 18 or later
- A [Groq](https://groq.com/) API key

### 1. Clone the repository

```bash
git clone https://github.com/sandeepsharma20/Smart-AI-Assistant.git
cd Smart-AI-Assistant
```

### 2. Create and activate a Python environment

```bash
python -m venv venv
source venv/bin/activate
```

Windows PowerShell:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Install backend dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the repository root:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b

JWT_SECRET_KEY=replace-with-a-random-secret-at-least-32-characters
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

`GROQ_API_KEY` and `JWT_SECRET_KEY` are required. `GROQ_MODEL`, `JWT_ALGORITHM`, and `ACCESS_TOKEN_EXPIRE_MINUTES` have defaults.

Generate a suitable JWT secret:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

### 5. Install frontend dependencies

```bash
cd smart-ai-assistant-frontend
npm install
cp .env.example .env
```

Set the frontend API target in `.env` if needed:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

## Running the Application

### Start the backend

From the repository root:

```bash
uvicorn api.main:app --reload --host 127.0.0.1 --port 8000
```

API documentation is available at:

- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`
- Health check: `http://127.0.0.1:8000/health`

### Start the frontend

In a second terminal:

```bash
cd smart-ai-assistant-frontend
npm run dev
```

Open `http://127.0.0.1:5173`.

### Run the CLI

From the repository root:

```bash
python main.py
```

The CLI supports:

- Normal conversational input
- `clear` to reset conversation history
- `exit` to stop the application

## Tool Calling

The model can automatically choose from registered LangChain tools:

### Calculator

Uses a restricted AST evaluator rather than `eval()`. Supported operations include addition, subtraction, multiplication, division, exponentiation, and unary negation.

Example:

```text
What is (125 * 8) / 4?
```

### Wikipedia

Queries the Wikipedia API, returns up to three relevant article extracts, and includes full article URLs for citations.

Example:

```text
Find information about the Python programming language.
```

Tool calls are validated against Pydantic schemas, executed asynchronously, and limited to five tool rounds per chat request. Unknown tools and tool failures are converted into tool messages so the model can safely explain the failure.

## Conversation Memory

Conversation state is stored in `data/conversations.db`:

- `conversations` stores session summaries and update timestamps.
- `messages` stores serialized LangChain messages per session.

The `ConversationManager`:

1. Adds user and assistant messages in chronological order.
2. Uses `cl100k_base` token counting.
3. Keeps a configurable response reserve.
4. Retains the most recent conversation turns.
5. Summarizes older turns with the LLM.
6. Persists only the retained history and updated summary.
7. Uses SQLite WAL mode and foreign-key constraints.

An `asyncio.Lock` per session prevents concurrent operations in the same chat session from interleaving history updates.

## Evaluation

Run the test suite:

```bash
pytest
```

The repository contains:

- Answer precision, recall, and F1 evaluation
- Tool-selection evaluation
- Conversation-memory behavior checks
- Insufficient-information and uncertainty checks
- LLM judge utilities
- Report generation utilities
- Unit tests for memory, chat, error handling, and tool execution

Evaluation cases are defined in `evaluation/test_cases.json`.

## Security and Reliability

The project includes several practical application safeguards:

- Argon2 password hashing through `pwdlib`
- JWT HS256 tokens with configurable expiry
- Session ownership verification for every protected conversation operation
- Pydantic `extra="forbid"` request models
- Email and message validation
- Maximum 10,000-character message validation
- Maximum 100-character session ID validation
- 1 MB request-body limit
- Per-IP, sliding-window rate limiting
- A separate chat limit of 10 requests per 60 seconds
- Security headers for MIME, framing, referrer, cache, and permissions policies
- CORS restricted to localhost development origins
- Rotating logs capped at 5 MB with three backups
- LLM invocation and streaming timeouts
- A maximum of five tool rounds per interaction
- Graceful shutdown for database resources

## Production Concepts Implemented

This project applies several concepts that are important for production GenAI systems:

- **Service separation:** HTTP, orchestration, memory, authentication, and tool layers remain independently understandable.
- **Conversation isolation:** Sessions are linked to authenticated users, and ownership is verified before access.
- **Context-window engineering:** Older conversation turns are summarized instead of sending unlimited history to the model.
- **Retrieval/tool boundaries:** External capabilities are exposed as typed tools with argument validation and controlled execution.
- **Safe tool execution:** The calculator uses a restricted syntax tree instead of arbitrary code execution.
- **Streaming UX:** SSE reduces perceived latency and exposes token progress without waiting for the whole generation.
- **Timeout and retry handling:** Provider clients and chat workflows enforce maximum waiting times and bounded retries.
- **Session concurrency control:** Per-session locks prevent overlapping writes and response generation.
- **Input boundaries:** Request schemas, length limits, body limits, and tool schemas reduce malformed or oversized inputs.
- **Authentication and authorization:** JWT identity is separated from resource ownership checks.
- **Defense against abuse:** IP-based rate limiting and chat-specific limits protect downstream LLM capacity.
- **Observability:** Structured application events and rotating file logs support basic debugging and operations.
- **Graceful degradation:** Empty responses, timeouts, provider failures, and unknown-tool failures are handled explicitly.
- **Evaluation-first design:** Separate answer, tool, and memory evaluation utilities support quality measurement.
- **Responsibility-aware prompting:** The system prompt discourages unsupported claims and requires tool citations.
- **Configuration by environment:** API keys, model selection, JWT settings, frontend API URLs, and token expiry are externally configurable.

## Known Production Limitations

Before deploying to a shared or public environment, address these limitations:

- SQLite is appropriate for local use and low-volume deployments, but a managed relational database is preferable for concurrency and failover.
- The rate limiter is stored in process memory and is not shared across workers or server instances.
- CORS is restricted to fixed localhost origins.
- The JWT is stored in browser `localStorage`; consider secure, HttpOnly, SameSite cookies for stronger web security.
- Password-reset, account verification, refresh tokens, and MFA are not implemented.
- Logs are local files; production deployments should export logs to a centralized observability platform.
- There are no Docker, Kubernetes, CI/CD, or infrastructure-as-code assets.
- The API currently has no metrics/tracing export such as Prometheus or OpenTelemetry.
- Tool access is limited to calculator and Wikipedia.
- The in-process session lock is not distributed across multiple application replicas.
- Secrets and database backups require an external production strategy.

## Future Improvements

- PostgreSQL or a managed SQL database
- Redis-backed rate limiting and distributed session locking
- Redis or database-backed short-lived response caching
- Secure refresh-token rotation and cookie-based sessions
- Role-based authorization
- RAG/vector retrieval with source grounding
- Additional validated tools and human approval for risky actions
- Prometheus metrics and OpenTelemetry tracing
- Centralized error and log aggregation
- Docker Compose and cloud deployment manifests
- CI/CD with build, test, lint, and security scans
- Load testing and LLM cost/latency budgets
- Streaming cancellation and request tracing
- Frontend markdown rendering and copy/download actions

## License

No license file is currently included in this repository. Add a license before using or distributing the project outside personal or educational contexts.

## Author

[Sandeep Sharma](https://github.com/sandeepsharma20)
