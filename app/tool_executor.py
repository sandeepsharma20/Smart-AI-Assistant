import asyncio
import json

from langchain_core.messages import ToolMessage

from app.tool_calling import tool_map
from app.logger import logger


# ==========================================
# TOOL RESULT CONVERSION
# ==========================================

def serialize_tool_result(result):

    if isinstance(result, str):

        return result

    try:

        return json.dumps(
            result,
            ensure_ascii=False,
            default=str
        )

    except Exception:

        return str(result)


# ==========================================
# SINGLE TOOL EXECUTION
# ==========================================

async def execute_single_tool(tool_call):

    tool_name = tool_call.get("name", "unknown")
    tool_args = tool_call.get("args", {})
    tool_call_id = tool_call.get("id")

    logger.info(
        "Executing tool: %s",
        tool_name
    )

    try:

        # Validate tool existence.

        selected_tool = tool_map.get(
            tool_name
        )

        if selected_tool is None:

            raise ValueError(
                f"Unknown tool: {tool_name}"
            )

        if not tool_call_id:

            raise ValueError(
                "Missing tool call ID."
            )

        if not isinstance(tool_args, dict):

            raise ValueError(
                "Tool arguments must be a dictionary."
            )

        # Validate arguments.

        schema = selected_tool.args_schema

        if schema is not None:

            validated_args = schema.model_validate(
                tool_args
            )

            tool_args = validated_args.model_dump()

        # Execute synchronous tool in a separate thread.

        result = await asyncio.to_thread(
            selected_tool.invoke,
            tool_args
        )

        result = serialize_tool_result(
            result
        )

        logger.info(
            "Tool executed successfully: %s",
            tool_name
        )

    except Exception as error:

        logger.exception(
            "Tool execution failed: %s",
            tool_name
        )

        result = (
            f"Tool execution failed: {str(error)}"
        )

    return ToolMessage(
        content=result,
        tool_call_id=tool_call_id,
        name=tool_name
    )


# ==========================================
# MULTIPLE TOOL EXECUTION
# ==========================================

async def execute_tools(ai_message):

    tool_calls = ai_message.tool_calls

    if not tool_calls:

        return []

    tasks = [
        execute_single_tool(tool_call)
        for tool_call in tool_calls
    ]

    tool_messages = await asyncio.gather(
        *tasks
    )

    return tool_messages