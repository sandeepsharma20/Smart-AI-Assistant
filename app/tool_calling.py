from app.llm import llm
from app.tools.tool_registry import tools

llm_with_tools = llm.bind_tools(
    tools,
    tool_choice="auto"
)

tool_map = {
    tool.name: tool
    for tool in tools
}