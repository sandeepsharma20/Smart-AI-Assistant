import asyncio

from app.llm import llm
from app.memory import ConversationManager

from app.tool_calling import llm_with_tools
from app.tool_executor import execute_tools

memory = ConversationManager()

SESSION_ID = "user_1"


async def chat(user_input):

    # 1. Save user message
    memory.add_user_message(SESSION_ID, user_input)

    # 2. Get conversation history
    messages = memory.get_messages(SESSION_ID)

    # 3. First LLM interaction
    response = await llm_with_tools.ainvoke(messages)

    # 4. Handle tool calls
    while response.tool_calls:

        # Save AI tool-call message
        messages.append(response)

        # Execute tools concurrently
        tool_messages = await execute_tools(response)

        # Add tool results
        messages.extend(tool_messages)

        # Ask LLM again
        response = await llm_with_tools.ainvoke(messages)

    # 5. Stream final response
    full_response = ""

    print("\nAI: ", end="", flush=True)

    async for chunk in llm.astream(messages):

        content = chunk.content

        if isinstance(content, str):

            print(content, end="", flush=True)

            full_response += content

    print()

    # 6. Save final AI response
    memory.add_ai_message(SESSION_ID, full_response)


async def main():

    print("Smart AI Assistant Started!")

    print("Type 'exit' to quit.")
    print("Type 'clear' to reset conversation.\n")

    while True:

        user_input = input("You: ").strip()

        if user_input.lower() == "exit":
            print("Goodbye!")
            break

        if user_input.lower() == "clear":

            memory.clear_history(SESSION_ID)

            print("Conversation cleared!\n")

            continue

        if not user_input:
            continue

        try:
            await chat(user_input)

        except Exception as e:
            print(f"\nError: {e}\n")


if __name__ == "__main__":
    asyncio.run(main())