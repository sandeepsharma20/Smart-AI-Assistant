import logging

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse


logger = logging.getLogger("AI_Assistant")


# ==========================================
# 1. SECURITY HEADERS MIDDLEWARE
# ==========================================

class SecurityHeadersMiddleware(BaseHTTPMiddleware):

    async def dispatch(self, request, call_next):

        response = await call_next(request)

        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"

        response.headers["Referrer-Policy"] = (
            "strict-origin-when-cross-origin"
        )

        response.headers["Cache-Control"] = "no-store"

        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=()"
        )

        return response


# ==========================================
# 2. REQUEST SIZE LIMIT MIDDLEWARE
# ==========================================

class RequestSizeLimitMiddleware(BaseHTTPMiddleware):

    def __init__(self, app, max_body_size=1024 * 1024):

        super().__init__(app)

        self.max_body_size = max_body_size

    async def dispatch(self, request, call_next):

        content_length = request.headers.get("content-length")

        if content_length is not None:

            try:
                content_length = int(content_length)

            except ValueError:

                return JSONResponse(
                    status_code=400,
                    content={
                        "success": False,
                        "error": "Invalid Content-Length header."
                    }
                )

            if content_length < 0:

                return JSONResponse(
                    status_code=400,
                    content={
                        "success": False,
                        "error": "Invalid Content-Length header."
                    }
                )

            if content_length > self.max_body_size:

                return JSONResponse(
                    status_code=413,
                    content={
                        "success": False,
                        "error": "Request body too large.",
                        "max_size_mb": 1
                    }
                )

        return await call_next(request)


# ==========================================
# 3. REQUEST LOGGING MIDDLEWARE
# ==========================================

class RequestLoggingMiddleware(BaseHTTPMiddleware):

    async def dispatch(self, request, call_next):

        logger.info(
            "Incoming request: %s %s",
            request.method,
            request.url.path
        )

        try:

            response = await call_next(request)

            logger.info(
                "Request completed: %s %s | Status: %s",
                request.method,
                request.url.path,
                response.status_code
            )

            return response

        except Exception:

            logger.exception(
                "Request failed: %s %s",
                request.method,
                request.url.path
            )

            raise