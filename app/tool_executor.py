from langchain_core.messages import ToolMessage

from app.tool_calling import tool_map


def execute_tools(ai_message):

    tool_messages = []

    for tool_call in ai_message.tool_calls:

        tool_name = tool_call["name"]
        tool_args = tool_call["args"]
        tool_call_id = tool_call["id"]

        print(f"\nExecuting tool: {tool_name}")

        try:

            # Find requested tool
            selected_tool = tool_map.get(tool_name)

            if selected_tool is None:
                raise ValueError("Unknown tool")

            # Validate arguments using Pydantic
            schema = selected_tool.args_schema

            validated_args = schema.model_validate(tool_args)

            # Execute Python function
            result = selected_tool.invoke(
                validated_args.model_dump()
            )

        except Exception as e:

            result = f"Tool execution failed: {str(e)}"

        # Create ToolMessage
        tool_message = ToolMessage(
            content=str(result),
            tool_call_id=tool_call_id,
            name=tool_name
        )

        tool_messages.append(tool_message)

    return tool_messages