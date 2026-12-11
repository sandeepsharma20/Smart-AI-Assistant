import time
import asyncio

from collections import defaultdict, deque

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse


class RateLimitMiddleware(BaseHTTPMiddleware):

    def __init__(
        self,
        app,
        default_limit=60,
        chat_limit=10,
        window_seconds=60
    ):

        super().__init__(app)

        self.default_limit = default_limit
        self.chat_limit = chat_limit
        self.window_seconds = window_seconds

        self.requests = defaultdict(deque)

        self.lock = asyncio.Lock()

        self.cleanup_interval = 300
        self.last_cleanup = time.monotonic()

    async def dispatch(self, request, call_next):

        # Health endpoint remains unrestricted
        if request.url.path == "/health":
            return await call_next(request)

        client_ip = (
            request.client.host
            if request.client
            else "unknown"
        )

        path = request.url.path

        limit = (
            self.chat_limit
            if path == "/chat"
            else self.default_limit
        )

        key = f"{client_ip}:{path}"

        current_time = time.monotonic()

        async with self.lock:

            # Clean expired request records periodically
            if (
                current_time - self.last_cleanup
                >= self.cleanup_interval
            ):

                expired_keys = []

                for stored_key, timestamps in self.requests.items():

                    while (
                        timestamps
                        and current_time - timestamps[0]
                        >= self.window_seconds
                    ):
                        timestamps.popleft()

                    if not timestamps:
                        expired_keys.append(stored_key)

                for expired_key in expired_keys:
                    del self.requests[expired_key]

                self.last_cleanup = current_time

            request_times = self.requests[key]

            # Remove expired requests for current client
            while (
                request_times
                and current_time - request_times[0]
                >= self.window_seconds
            ):

                request_times.popleft()

            # Check rate limit
            if len(request_times) >= limit:

                retry_after = max(
                    1,
                    int(
                        self.window_seconds
                        - (current_time - request_times[0])
                    )
                )

                return JSONResponse(
                    status_code=429,
                    content={
                        "success": False,
                        "error": "Too many requests.",
                        "message": "Rate limit exceeded. Try again later."
                    },
                    headers={
                        "Retry-After": str(retry_after)
                    }
                )

            request_times.append(current_time)

        response = await call_next(request)

        return response