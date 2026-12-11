import asyncio
import html

from langchain_core.messages import message_chunk_to_message

from app.llm import llm
from app.memory import ConversationManager
from app.tool_calling import llm_with_tools
from app.tool_executor import execute_tools
from app.exceptions import LLMTimeoutError
from app.logger import logger


# ==========================================
# CONFIGURATION
# ==========================================

LLM_TIMEOUT = 35
MAX_TOOL_ROUNDS = 5


class ChatService:

    def __init__(self):

        self.memory = ConversationManager()
        self.session_locks = {}

    # ==========================================
    # INPUT VALIDATION
    # ==========================================

    def validate_chat_input(self, session_id, user_input):

        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("Invalid session ID.")

        if not isinstance(user_input, str) or not user_input.strip():
            raise ValueError("Message cannot be empty.")

        return session_id.strip(), user_input.strip()

    # ==========================================
    # SESSION LOCK
    # ==========================================

    def get_session_lock(self, session_id):

        if session_id not in self.session_locks:
            self.session_locks[session_id] = asyncio.Lock()

        return self.session_locks[session_id]

    # ==========================================
    # NORMAL LLM INVOCATION
    # ==========================================

    async def invoke_with_timeout(self, runnable, messages):

        try:

            return await asyncio.wait_for(
                runnable.ainvoke(messages),
                timeout=LLM_TIMEOUT
            )

        except asyncio.TimeoutError:

            logger.error(
                "LLM invocation timed out after %s seconds",
                LLM_TIMEOUT
            )

            raise LLMTimeoutError(
                "LLM request exceeded application timeout."
            )

        except Exception:

            logger.exception("LLM invocation failed")
            raise

    # ==========================================
    # STREAMING LLM INVOCATION
    # ==========================================

    async def stream_llm_response(
        self,
        messages,
        response_holder
    ):

        accumulated_chunk = None

        try:

            async with asyncio.timeout(LLM_TIMEOUT):

                async for chunk in llm_with_tools.astream(messages):

                    if accumulated_chunk is None:
                        accumulated_chunk = chunk

                    else:
                        accumulated_chunk += chunk

                    content = self.extract_chunk_text(chunk)

                    if content:
                        yield content

        except TimeoutError:

            logger.error(
                "LLM streaming timed out after %s seconds",
                LLM_TIMEOUT
            )

            raise LLMTimeoutError(
                "LLM streaming exceeded application timeout."
            )

        except asyncio.CancelledError:

            logger.warning("LLM streaming cancelled")
            raise

        except Exception:

            logger.exception("LLM streaming failed")
            raise

        if accumulated_chunk is None:

            raise RuntimeError(
                "LLM returned an empty streaming response."
            )

        # Store the final AIMessage in the holder.
        # No return statement is needed in this generator.

        response_holder["response"] = message_chunk_to_message(
            accumulated_chunk
        )

    # ==========================================
    # CHUNK TEXT EXTRACTION
    # ==========================================

    def extract_chunk_text(self, chunk):

        content = getattr(chunk, "content", "")

        if isinstance(content, str):
            return content

        if isinstance(content, list):

            text_parts = []

            for block in content:

                if isinstance(block, str):
                    text_parts.append(block)

                elif isinstance(block, dict):

                    if block.get("type") == "text":

                        text_parts.append(
                            block.get("text", "")
                        )

            return "".join(text_parts)

        return ""

    # ==========================================
    # TOOL EXECUTION
    # ==========================================

    async def process_tool_calls(
        self,
        response,
        messages,
        session_id
    ):

        tool_rounds = 0

        while response.tool_calls:

            tool_rounds += 1

            if tool_rounds > MAX_TOOL_ROUNDS:

                raise RuntimeError(
                    "Maximum tool execution rounds exceeded."
                )

            logger.info(
                "Processing %d tool calls. Round: %d",
                len(response.tool_calls),
                tool_rounds
            )

            self.memory.add_message(
                session_id,
                response
            )

            messages.append(response)

            tool_messages = await execute_tools(response)

            for tool_message in tool_messages:

                self.memory.add_message(
                    session_id,
                    tool_message
                )

            messages.extend(tool_messages)

            response = await self.invoke_with_timeout(
                llm_with_tools,
                messages
            )

        return response

    # ==========================================
    # RESPONSE EXTRACTION
    # ==========================================

    def extract_response(self, response):

        content = response.content

        if isinstance(content, list):

            text_parts = []

            for block in content:

                if isinstance(block, dict):

                    if block.get("type") == "text":

                        text_parts.append(
                            block.get("text", "")
                        )

                elif isinstance(block, str):

                    text_parts.append(block)

            content = "".join(text_parts)

        elif not isinstance(content, str):

            content = str(content or "")

        return html.unescape(content).strip()

    # ==========================================
    # NORMAL CHAT
    # ==========================================

    async def chat(self, session_id, user_input):

        session_id, user_input = self.validate_chat_input(
            session_id,
            user_input
        )

        lock = self.get_session_lock(session_id)

        async with lock:

            logger.info(
                "Chat request received: %s",
                session_id
            )

            self.memory.add_user_message(
                session_id,
                user_input
            )

            messages = await self.memory.prepare_messages(
                session_id,
                llm
            )

            response = await self.invoke_with_timeout(
                llm_with_tools,
                messages
            )

            response = await self.process_tool_calls(
                response,
                messages,
                session_id
            )

            full_response = self.extract_response(response)

            if not full_response:

                full_response = (
                    "I couldn't generate a response. "
                    "Please try again."
                )

            self.memory.add_ai_message(
                session_id,
                full_response
            )

            logger.info(
                "Chat request completed: %s",
                session_id
            )

            return full_response

    # ==========================================
    # STREAMING CHAT
    # ==========================================

    async def chat_stream(self, session_id, user_input):

        session_id, user_input = self.validate_chat_input(
            session_id,
            user_input
        )

        lock = self.get_session_lock(session_id)

        async with lock:

            logger.info(
                "Streaming chat started: %s",
                session_id
            )

            self.memory.add_user_message(
                session_id,
                user_input
            )

            messages = await self.memory.prepare_messages(
                session_id,
                llm
            )

            tool_rounds = 0

            try:

                while True:

                    response_holder = {}

                    # ----------------------------------
                    # STREAM LLM RESPONSE
                    # ----------------------------------

                    async for token in self.stream_llm_response(
                        messages,
                        response_holder
                    ):

                        yield token

                    response = response_holder.get("response")

                    if response is None:

                        raise RuntimeError(
                            "Could not assemble LLM response."
                        )

                    # ----------------------------------
                    # CHECK TOOL CALLS
                    # ----------------------------------

                    if response.tool_calls:

                        tool_rounds += 1

                        if tool_rounds > MAX_TOOL_ROUNDS:

                            raise RuntimeError(
                                "Maximum tool execution rounds exceeded."
                            )

                        logger.info(
                            "Tool calls detected. Round: %d",
                            tool_rounds
                        )

                        self.memory.add_message(
                            session_id,
                            response
                        )

                        messages.append(response)

                        tool_messages = await execute_tools(
                            response
                        )

                        for tool_message in tool_messages:

                            self.memory.add_message(
                                session_id,
                                tool_message
                            )

                        messages.extend(tool_messages)

                        continue

                    # ----------------------------------
                    # FINAL RESPONSE
                    # ----------------------------------

                    full_response = self.extract_response(
                        response
                    )

                    if not full_response:

                        full_response = (
                            "I couldn't generate a response. "
                            "Please try again."
                        )

                        yield full_response

                    # ----------------------------------
                    # SAVE FINAL RESPONSE
                    # ----------------------------------

                    self.memory.add_ai_message(
                        session_id,
                        full_response
                    )

                    logger.info(
                        "Streaming chat completed: %s",
                        session_id
                    )

                    break

            except asyncio.CancelledError:

                logger.warning(
                    "Streaming cancelled: %s",
                    session_id
                )

                raise

            except Exception:

                logger.exception(
                    "Streaming chat failed: %s",
                    session_id
                )

                raise

    # ==========================================
    # DISPLAY HISTORY
    # ==========================================

    def get_history(self, session_id):

        history = self.memory.get_history(session_id)

        display_history = []

        for message in history:

            if message.type == "tool":
                continue

            if message.type == "ai" and getattr(
                message,
                "tool_calls",
                None
            ):
                continue

            content = self.extract_response(message)

            if content:
                display_history.append(message)

        return display_history

    # ==========================================
    # CLEAR HISTORY
    # ==========================================

    async def clear_history(self, session_id):

        lock = self.get_session_lock(session_id)

        async with lock:

            self.memory.clear_history(session_id)

            logger.info(
                "Conversation history cleared: %s",
                session_id
            )

    # ==========================================
    # SHUTDOWN
    # ==========================================

    def close(self):

        self.memory.close()

        self.session_locks.clear()

        logger.info("Chat service closed")


# ==========================================
# SHARED SERVICE INSTANCE
# ==========================================

chat_service = ChatService()