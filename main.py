from app.llm import llm
from app.memory import ConversationManager

from app.tool_calling import llm_with_tools
from app.tool_executor import execute_tools

memory = ConversationManager()

SESSION_ID = "user_1"


def chat(user_input):

    # Save user message
    memory.add_user_message(SESSION_ID, user_input)

    # Get conversation history
    messages = memory.get_messages(SESSION_ID)

    # First LLM interaction: Decide whether a tool is needed
    response = llm_with_tools.invoke(messages)

    # Check whether LLM requested a tool
    if response.tool_calls:

        # Add AI tool-call message
        messages.append(response)

        # Execute requested tools
        tool_messages = execute_tools(response)

        # Add tool results to conversation
        messages.extend(tool_messages)

        # Second LLM interaction: Generate final answer
        response = llm.stream(messages)

        full_response = ""

        print("\nAI: ", end="", flush=True)

        for chunk in response:

            content = chunk.content

            if isinstance(content, str):

                print(content, end="", flush=True)

                full_response += content

        print()

    else:

        # No tool required
        full_response = response.content

        print("\nAI:", full_response)

    # Save final response
    memory.add_ai_message(SESSION_ID, full_response)


def main():

    print("Smart AI Assistant Started!")

    print("Type 'exit' to quit.")
    print("Type 'clear' to reset conversation.\n")

    while True:

        user_input = input("You: ")

        if user_input.lower() == "exit":
            break

        if user_input.lower() == "clear":

            memory.clear_history(SESSION_ID)

            print("Conversation cleared!\n")

            continue

        chat(user_input)


if __name__ == "__main__":
    main()