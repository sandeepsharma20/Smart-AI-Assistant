# Smart AI Assistant Frontend

React + Vite frontend for the FastAPI Smart AI Assistant backend.

## Requirements
- Node.js 18+ (Node 20 LTS recommended)
- FastAPI backend running at `http://127.0.0.1:8000`

## Setup

```powershell
cd smart-ai-assistant-frontend
npm install
```

Create `.env` from `.env.example` if you want to change the backend URL:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Start the frontend:

```powershell
npm run dev
```

Open `http://127.0.0.1:5173`.

## Backend CORS requirement

In `api/main.py`, add this import:

```python
from fastapi.middleware.cors import CORSMiddleware
```

Then register CORS middleware after creating `app = FastAPI(...)`:

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)
```

CORS middleware should be registered so preflight OPTIONS requests are handled. If browser requests fail with a CORS error, check that the middleware is active and restart FastAPI.

## API endpoints expected

- `POST /auth/register` JSON `{ "email": "...", "password": "..." }`
- `POST /auth/login` JSON `{ "email": "...", "password": "..." }`
- `GET /auth/me` Bearer token
- `POST /sessions` Bearer token
- `POST /chat` JSON `{ "session_id": "...", "message": "..." }` + Bearer token
- `GET /history/{session_id}` Bearer token
- `DELETE /history` JSON `{ "session_id": "..." }` + Bearer token

The frontend stores the access token and active session ID in browser localStorage. Logout clears both.
