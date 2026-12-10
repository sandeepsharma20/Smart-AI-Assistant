import asyncio

from app.llm import llm
from app.memory import ConversationManager

from app.tool_calling import llm_with_tools
from app.tool_executor import execute_tools

from app.error_handler import handle_error
from app.exceptions import LLMTimeoutError
from app.logger import logger


# Configuration
SESSION_ID = "user_1"
LLM_TIMEOUT = 35

memory = ConversationManager()


# --------------------------------------------------
# LLM INVOCATION WITH TIMEOUT
# --------------------------------------------------

async def invoke_with_timeout(runnable, messages):

    logger.info("LLM invocation started")

    try:
        response = await asyncio.wait_for(
            runnable.ainvoke(messages),
            timeout=LLM_TIMEOUT
        )

        logger.info("LLM invocation completed successfully")

        return response

    except asyncio.TimeoutError:

        logger.error("LLM invocation timed out")

        raise LLMTimeoutError(
            "LLM request exceeded application timeout."
        )

    except Exception:

        logger.exception("LLM invocation failed")
        raise


# --------------------------------------------------
# STREAM FINAL RESPONSE
# --------------------------------------------------

async def stream_response(messages):

    full_response = ""

    logger.info("Response streaming started")

    print("\nAI: ", end="", flush=True)

    stream = llm.astream(messages)

    try:

        while True:

            try:
                # Timeout if no new chunk arrives within the limit
                chunk = await asyncio.wait_for(
                    stream.__anext__(),
                    timeout=LLM_TIMEOUT
                )

            except StopAsyncIteration:
                break

            content = chunk.content

            if isinstance(content, str) and content:

                print(content, end="", flush=True)

                full_response += content

        print()

        logger.info(
            "Streaming completed. Characters generated: %d",
            len(full_response)
        )

        return full_response

    except asyncio.TimeoutError:

        logger.error("Response streaming timed out")

        print("\nResponse timed out.")

        raise LLMTimeoutError(
            "LLM streaming timed out."
        )

    except Exception:

        logger.exception("Response streaming failed")

        print("\nResponse interrupted.")

        raise

    finally:

        # Release the stream generator if it supports aclose()
        await stream.aclose()


# --------------------------------------------------
# TOOL EXECUTION LOOP
# --------------------------------------------------

async def process_tool_calls(response, messages):

    while response.tool_calls:

        tool_count = len(response.tool_calls)

        logger.info(
            "LLM requested %d tool call(s)",
            tool_count
        )

        # Save assistant tool-call message
        memory.add_message(SESSION_ID, response)

        messages.append(response)

        logger.info("Tool execution started")

        tool_messages = await execute_tools(response)

        # Save tool results
        for tool_message in tool_messages:

            memory.add_message(
                SESSION_ID,
                tool_message
            )

        messages.extend(tool_messages)

        logger.info("Tool execution completed")

        # Ask LLM to process tool results
        response = await invoke_with_timeout(
            llm_with_tools,
            messages
        )

    return response


# --------------------------------------------------
# MAIN CHAT FUNCTION
# --------------------------------------------------

async def chat(user_input):

    logger.info("New chat request received")

    try:

        # 1. Save user message
        memory.add_user_message(
            SESSION_ID,
            user_input
        )

        # 2. Prepare conversation context
        messages = await memory.prepare_messages(
            SESSION_ID,
            llm
        )

        logger.info("Conversation context prepared")

        # 3. First LLM interaction
        response = await invoke_with_timeout(
            llm_with_tools,
            messages
        )

        # 4. Execute tools if requested
        response = await process_tool_calls(
            response,
            messages
        )

        # 5. Generate final streaming response
        full_response = await stream_response(messages)

        # 6. Persist final AI response
        if full_response:

            memory.add_ai_message(
                SESSION_ID,
                full_response
            )

            logger.info("AI response saved successfully")

        else:

            logger.warning("LLM returned an empty response")

        logger.info("Chat request completed successfully")

    except Exception as error:

        logger.exception("Chat request failed")

        print(f"\nError: {handle_error(error)}")


# --------------------------------------------------
# APPLICATION ENTRY POINT
# --------------------------------------------------

async def main():

    logger.info("AI Assistant started")

    try:

        while True:

            try:

                user_input = await asyncio.to_thread(
                    input,
                    "\nYou: "
                )

                user_input = user_input.strip()

            except EOFError:

                logger.info("Input stream closed")
                break

            # Exit command
            if user_input.lower() == "exit":

                logger.info("User requested shutdown")
                break

            # Clear conversation
            if user_input.lower() == "clear":

                memory.clear_history(SESSION_ID)

                logger.info("Conversation history cleared")

                print("Conversation cleared.")

                continue

            # Ignore empty input
            if not user_input:
                continue

            await chat(user_input)

    except KeyboardInterrupt:

        logger.warning("Application interrupted by user")

    except Exception:

        logger.exception("Unexpected application failure")

        raise

    finally:

        logger.info("Closing conversation memory")

        memory.close()

        logger.info("AI Assistant stopped")


# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------

if __name__ == "__main__":

    try:

        asyncio.run(main())

    except KeyboardInterrupt:

        pass