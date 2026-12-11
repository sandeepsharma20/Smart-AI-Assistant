import asyncio

from app.chat_service import chat_service
from app.error_handler import handle_error
from app.logger import logger




# ----------------------------------
# CONFIGURATION
# ----------------------------------

SESSION_ID = "cli_user"


# ----------------------------------
# DISPLAY RESPONSE
# ----------------------------------

def display_response(response):

    if not response or not response.strip():

        print("\nAI returned an empty response.")

        logger.warning("Empty AI response received")

        return

    print(f"\nAI: {response}")

    logger.info(
        "Response displayed. Characters: %d",
        len(response)
    )


# ----------------------------------
# CHAT FUNCTION
# ----------------------------------

async def chat(user_input):

    logger.info("New CLI chat request received")

    try:

        response = await chat_service.chat(
            SESSION_ID,
            user_input
        )

        display_response(response)

        return response

    except Exception as error:

        logger.exception("CLI chat request failed")

        print(f"\nError: {handle_error(error)}")

        return None


# ----------------------------------
# CLEAR CONVERSATION
# ----------------------------------

async def clear_conversation():

    try:

        await chat_service.clear_history(
            SESSION_ID
        )

        print("\nConversation cleared.")

        logger.info("CLI conversation cleared")

    except Exception as error:

        logger.exception("Failed to clear conversation")

        print(f"\nError: {handle_error(error)}")


# ----------------------------------
# INPUT HANDLER
# ----------------------------------

async def get_user_input():

    return await asyncio.to_thread(
        input,
        "\nYou: "
    )


# ----------------------------------
# MAIN APPLICATION
# ----------------------------------

async def main():

    logger.info("Smart AI Assistant CLI started")

    print("\nSmart AI Assistant Started!")
    print("Type 'exit' to quit.")
    print("Type 'clear' to reset conversation.")

    try:

        while True:

            try:

                user_input = await get_user_input()

                user_input = user_input.strip()

            except EOFError:

                logger.info("Input stream closed")

                break

            except KeyboardInterrupt:

                logger.warning("User interrupted input")

                break

            # Exit application
            if user_input.lower() == "exit":

                logger.info("User requested shutdown")

                break

            # Clear conversation
            if user_input.lower() == "clear":

                await clear_conversation()

                continue

            # Ignore empty input
            if not user_input:

                continue

            # Process chat
            await chat(user_input)

    except Exception:

        logger.exception(
            "Unexpected CLI application failure"
        )

        raise

    finally:

        logger.info("Shutting down CLI application")

        logger.info("Smart AI Assistant CLI stopped")


# ----------------------------------
# APPLICATION ENTRY POINT
# ----------------------------------

if __name__ == "__main__":

    try:

        asyncio.run(main())

    except KeyboardInterrupt:

        pass