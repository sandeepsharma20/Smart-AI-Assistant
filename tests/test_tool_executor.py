import pytest
from types import SimpleNamespace
from pydantic import BaseModel

from langchain_core.messages import ToolMessage
import app.tool_executor as executor


# Fake tool argument schema
class CalculatorArgs(BaseModel):
    a: int
    b: int


# Fake successful tool
class FakeCalculator:

    args_schema = CalculatorArgs

    def invoke(self, args):
        return args["a"] + args["b"]


# Fake tool that raises an exception
class FailingTool:

    args_schema = CalculatorArgs

    def invoke(self, args):
        raise RuntimeError("Something went wrong")


# Test 1: Unknown tool handling
@pytest.mark.asyncio
async def test_execute_unknown_tool():

    tool_call = {
        "name": "unknown_tool",
        "args": {},
        "id": "call_456"
    }

    result = await executor.execute_single_tool(tool_call)

    assert isinstance(result, ToolMessage)
    assert "Tool execution failed" in result.content
    assert "Unknown tool" in result.content
    assert result.tool_call_id == "call_456"
    assert result.name == "unknown_tool"


# Test 2: Successful tool execution
@pytest.mark.asyncio
async def test_execute_successful_tool(monkeypatch):

    monkeypatch.setattr(
        executor,
        "tool_map",
        {"calculator": FakeCalculator()}
    )

    tool_call = {
        "name": "calculator",
        "args": {"a": 10, "b": 5},
        "id": "call_123"
    }

    result = await executor.execute_single_tool(tool_call)

    assert isinstance(result, ToolMessage)
    assert result.content == "15"
    assert result.tool_call_id == "call_123"
    assert result.name == "calculator"


# Test 3: Tool execution failure
@pytest.mark.asyncio
async def test_execute_tool_failure(monkeypatch):

    monkeypatch.setattr(
        executor,
        "tool_map",
        {"calculator": FailingTool()}
    )

    tool_call = {
        "name": "calculator",
        "args": {"a": 10, "b": 5},
        "id": "call_789"
    }

    result = await executor.execute_single_tool(tool_call)

    assert isinstance(result, ToolMessage)
    assert "Tool execution failed" in result.content
    assert "Something went wrong" in result.content
    assert result.tool_call_id == "call_789"


# Test 4: Multiple tool execution
@pytest.mark.asyncio
async def test_execute_multiple_tools(monkeypatch):

    monkeypatch.setattr(
        executor,
        "tool_map",
        {"calculator": FakeCalculator()}
    )

    ai_message = SimpleNamespace(
        tool_calls=[
            {
                "name": "calculator",
                "args": {"a": 10, "b": 5},
                "id": "call_101"
            },
            {
                "name": "calculator",
                "args": {"a": 20, "b": 5},
                "id": "call_102"
            }
        ]
    )

    results = await executor.execute_tools(ai_message)

    assert len(results) == 2

    assert all(
        isinstance(result, ToolMessage)
        for result in results
    )

    assert results[0].content == "15"
    assert results[1].content == "25"

    assert results[0].tool_call_id == "call_101"
    assert results[1].tool_call_id == "call_102"