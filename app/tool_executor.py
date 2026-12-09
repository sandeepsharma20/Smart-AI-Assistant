import asyncio

from langchain_core.messages import ToolMessage

from app.tool_calling import tool_map


async def execute_single_tool(tool_call):

    tool_name = tool_call["name"]
    tool_args = tool_call["args"]
    tool_call_id = tool_call["id"]

    print(f"\nExecuting tool: {tool_name}")

    try:

        selected_tool = tool_map.get(tool_name)

        if selected_tool is None:
            raise ValueError("Unknown tool")

        # Validate arguments
        schema = selected_tool.args_schema

        validated_args = schema.model_validate(tool_args)

        # Execute synchronous tool in separate thread
        result = await asyncio.to_thread(
            selected_tool.invoke,
            validated_args.model_dump()
        )

    except Exception as e:

        result = f"Tool execution failed: {str(e)}"

    return ToolMessage(
        content=str(result),
        tool_call_id=tool_call_id,
        name=tool_name
    )


async def execute_tools(ai_message):

    tasks = [
        execute_single_tool(tool_call)
        for tool_call in ai_message.tool_calls
    ]

    tool_messages = await asyncio.gather(*tasks)

    return tool_messages