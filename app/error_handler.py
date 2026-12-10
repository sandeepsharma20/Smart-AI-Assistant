
from app.exceptions import (
    LLMAuthenticationError,
    LLMRateLimitError,
    LLMTimeoutError,
    ToolExecutionError,
    MemoryError,
    StreamingError
)


def handle_error(error):

    if isinstance(error, LLMAuthenticationError):

        return "Authentication failed. Check your API key."

    elif isinstance(error, LLMRateLimitError):

        return "API rate limit exceeded. Please try again later."

    elif isinstance(error, LLMTimeoutError):

        return "LLM request timed out. Please try again."

    elif isinstance(error, ToolExecutionError):

        return "Tool execution failed."

    elif isinstance(error, MemoryError):

        return "Conversation memory operation failed."

    elif isinstance(error, StreamingError):

        return "Response streaming interrupted."

    else:

        return "Something went wrong. Please try again."
