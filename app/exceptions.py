
class ApplicationError(Exception):
    """Base exception for our AI application."""


class LLMError(ApplicationError):
    """LLM-related errors."""


class LLMAuthenticationError(LLMError):
    """Invalid API key or authentication failure."""


class LLMRateLimitError(LLMError):
    """API rate limit exceeded."""


class LLMTimeoutError(LLMError):
    """LLM request timed out."""


class ToolExecutionError(ApplicationError):
    """Tool execution failed."""


class MemoryError(ApplicationError):
    """Conversation memory operation failed."""


class StreamingError(ApplicationError):
    """Streaming response failed."""
