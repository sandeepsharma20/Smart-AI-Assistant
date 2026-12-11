
from contextlib import asynccontextmanager
import json
import re

from fastapi import (
    FastAPI,
    HTTPException,
    Depends,
    status
)

from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware

from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    field_validator
)

from app.chat_service import chat_service
from app.error_handler import handle_error
from app.logger import logger

from api.auth_service import (
    auth_service,
    ACCESS_TOKEN_EXPIRE_MINUTES
)

from api.security import get_current_user
from api.rate_limiter import RateLimitMiddleware

from api.middleware import (
    SecurityHeadersMiddleware,
    RequestSizeLimitMiddleware,
    RequestLoggingMiddleware
)


# ==========================================
# CONFIGURATION
# ==========================================

MAX_MESSAGE_LENGTH = 10000
MAX_SESSION_ID_LENGTH = 100

CORS_ORIGINS = [
    "http://127.0.0.1:5173",
    "http://localhost:5173"
]


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def validate_email_address(value):

    value = value.strip().lower()

    if not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+",
        value
    ):
        raise ValueError("Invalid email address.")

    return value


def sse_event(event_type, **data):

    payload = {
        "type": event_type,
        **data
    }

    return (
        f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"
    )


def verify_session_access(user_id, session_id):

    is_owner = auth_service.verify_session_owner(
        user_id,
        session_id
    )

    if not is_owner:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found."
        )


# ==========================================
# REQUEST MODELS
# ==========================================

class RegisterRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    email: str = Field(
        min_length=5,
        max_length=254
    )

    password: str = Field(
        min_length=8,
        max_length=128
    )

    @field_validator("email")
    @classmethod
    def validate_email(cls, value):

        return validate_email_address(value)


class LoginRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    email: str = Field(
        min_length=5,
        max_length=254
    )

    password: str = Field(
        min_length=1,
        max_length=128
    )

    @field_validator("email")
    @classmethod
    def validate_email(cls, value):

        return validate_email_address(value)


class ChatRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    session_id: str = Field(
        min_length=1,
        max_length=MAX_SESSION_ID_LENGTH
    )

    message: str = Field(
        min_length=1,
        max_length=MAX_MESSAGE_LENGTH
    )

    @field_validator("session_id", "message")
    @classmethod
    def strip_values(cls, value):

        value = value.strip()

        if not value:
            raise ValueError("Field cannot be empty.")

        return value


class ClearRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    session_id: str = Field(
        min_length=1,
        max_length=MAX_SESSION_ID_LENGTH
    )

    @field_validator("session_id")
    @classmethod
    def strip_session_id(cls, value):

        value = value.strip()

        if not value:
            raise ValueError("Session ID cannot be empty.")

        return value


# ==========================================
# APPLICATION LIFECYCLE
# ==========================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    logger.info("FastAPI application started")

    yield

    logger.info("Shutting down FastAPI application")

    try:

        chat_service.close()

    except Exception:

        logger.exception(
            "Failed to close chat service"
        )


# ==========================================
# FASTAPI APPLICATION
# ==========================================

app = FastAPI(
    title="Smart AI Assistant",
    description="GenAI-powered conversational assistant",
    version="2.2.0",
    lifespan=lifespan
)


# ==========================================
# MIDDLEWARE
# ==========================================

app.add_middleware(
    SecurityHeadersMiddleware
)

app.add_middleware(
    RequestSizeLimitMiddleware,
    max_body_size=1024 * 1024
)

app.add_middleware(
    RequestLoggingMiddleware
)

app.add_middleware(
    RateLimitMiddleware,
    default_limit=60,
    chat_limit=10,
    window_seconds=60
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"]
)


# ==========================================
# HEALTH CHECK
# ==========================================

@app.get("/health")
async def health_check():

    return {
        "success": True,
        "status": "healthy",
        "application": "Smart AI Assistant"
    }


# ==========================================
# USER REGISTRATION
# ==========================================

@app.post(
    "/auth/register",
    status_code=status.HTTP_201_CREATED
)
async def register(request: RegisterRequest):

    try:

        user = auth_service.create_user(
            request.email,
            request.password
        )

        return {
            "success": True,
            "message": "Account created successfully.",
            "user": user
        }

    except ValueError as error:

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error)
        )

    except Exception:

        logger.exception("Registration failed")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Registration failed. Please try again."
        )


# ==========================================
# USER LOGIN
# ==========================================

@app.post("/auth/login")
async def login(request: LoginRequest):

    try:

        user = auth_service.get_user_by_email(
            request.email
        )

        if not user or not auth_service.verify_password(
            request.password,
            user["password_hash"]
        ):

            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password."
            )

        access_token = auth_service.create_access_token(
            user["id"]
        )

        return {
            "success": True,
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            "user": {
                "id": user["id"],
                "email": user["email"]
            }
        }

    except HTTPException:
        raise

    except Exception:

        logger.exception("Login failed")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Login failed. Please try again."
        )


# ==========================================
# CURRENT USER
# ==========================================

@app.get("/auth/me")
async def get_me(
    current_user: dict = Depends(get_current_user)
):

    return {
        "success": True,
        "user": current_user
    }


# ==========================================
# CREATE NEW CONVERSATION
# ==========================================

@app.post(
    "/sessions",
    status_code=status.HTTP_201_CREATED
)
async def create_session(
    current_user: dict = Depends(get_current_user)
):

    try:

        session_id = auth_service.create_session(
            current_user["id"]
        )

        return {
            "success": True,
            "message": "Conversation session created.",
            "session_id": session_id
        }

    except Exception:

        logger.exception("Session creation failed")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not create conversation."
        )


# ==========================================
# GET ALL USER CONVERSATIONS
# ==========================================

@app.get("/sessions")
async def get_sessions(
    current_user: dict = Depends(get_current_user)
):

    try:

        sessions = auth_service.get_user_sessions(
            current_user["id"]
        )

        return {
            "success": True,
            "total": len(sessions),
            "sessions": sessions
        }

    except Exception:

        logger.exception("Fetching sessions failed")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not retrieve conversations."
        )


# ==========================================
# DELETE CONVERSATION
# ==========================================

@app.delete("/sessions/{session_id}")
async def delete_session(
    session_id: str,
    current_user: dict = Depends(get_current_user)
):

    try:

        verify_session_access(
            current_user["id"],
            session_id
        )

        await chat_service.clear_history(
            session_id
        )

        deleted = auth_service.delete_session(
            current_user["id"],
            session_id
        )

        if not deleted:

            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found."
            )

        return {
            "success": True,
            "message": "Conversation deleted successfully.",
            "session_id": session_id
        }

    except HTTPException:
        raise

    except Exception:

        logger.exception("Session deletion failed")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not delete conversation."
        )


# ==========================================
# NORMAL CHAT ENDPOINT
# ==========================================

@app.post("/chat")
async def chat(
    request: ChatRequest,
    current_user: dict = Depends(get_current_user)
):

    try:

        verify_session_access(
            current_user["id"],
            request.session_id
        )

        response = await chat_service.chat(
            request.session_id,
            request.message
        )

        auth_service.update_session_activity(
            current_user["id"],
            request.session_id,
            request.message
        )

        return {
            "success": True,
            "session_id": request.session_id,
            "response": response
        }

    except HTTPException:
        raise

    except ValueError as error:

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error)
        )

    except Exception:

        logger.exception("Chat API failed")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Chat request failed. Please try again."
        )


# ==========================================
# STREAMING CHAT ENDPOINT
# ==========================================

@app.post("/chat/stream")
async def chat_stream(
    request: ChatRequest,
    current_user: dict = Depends(get_current_user)
):

    # Authenticate and verify ownership BEFORE
    # starting the streaming response.

    verify_session_access(
        current_user["id"],
        request.session_id
    )

    async def generate():

        completed = False

        try:

            logger.info(
                "Streaming chat started: %s",
                request.session_id
            )

            async for token in chat_service.chat_stream(
                request.session_id,
                request.message
            ):

                if token:

                    yield sse_event(
                        "token",
                        content=token
                    )

            completed = True

            auth_service.update_session_activity(
                current_user["id"],
                request.session_id,
                request.message
            )

            yield sse_event(
                "done",
                session_id=request.session_id
            )

            logger.info(
                "Streaming chat completed: %s",
                request.session_id
            )

        except Exception as error:

            logger.exception(
                "Streaming chat failed: %s",
                request.session_id
            )

            yield sse_event(
                "error",
                message=handle_error(error)
            )

        finally:

            if not completed:

                logger.warning(
                    "Streaming did not complete: %s",
                    request.session_id
                )

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


# ==========================================
# GET CONVERSATION HISTORY
# ==========================================

@app.get("/history/{session_id}")
async def get_history(
    session_id: str,
    current_user: dict = Depends(get_current_user)
):

    try:

        verify_session_access(
            current_user["id"],
            session_id
        )

        history = chat_service.get_history(
            session_id
        )

        return {
            "success": True,
            "session_id": session_id,
            "history": [
                {
                    "role": message.type,
                    "content": message.content
                }
                for message in history
            ]
        }

    except HTTPException:
        raise

    except Exception:

        logger.exception("History API failed")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not retrieve conversation history."
        )


# ==========================================
# CLEAR CONVERSATION HISTORY
# ==========================================

@app.delete("/history")
async def clear_history(
    request: ClearRequest,
    current_user: dict = Depends(get_current_user)
):

    try:

        verify_session_access(
            current_user["id"],
            request.session_id
        )

        await chat_service.clear_history(
            request.session_id
        )

        return {
            "success": True,
            "message": "Conversation cleared successfully.",
            "session_id": request.session_id
        }

    except HTTPException:
        raise

    except Exception:

        logger.exception("Clear history API failed")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not clear conversation history."
        )
