import pytest
from types import SimpleNamespace

import main as chat_module


# Test 1: Successful chat workflow
@pytest.mark.asyncio
async def test_chat_successful_response(monkeypatch):

    calls = []

    monkeypatch.setattr(
        chat_module.memory,
        "add_user_message",
        lambda session_id, message: calls.append(("user", message))
    )

    async def fake_prepare_messages(session_id, llm):
        return ["system message", "user message"]

    monkeypatch.setattr(
        chat_module.memory,
        "prepare_messages",
        fake_prepare_messages
    )

    monkeypatch.setattr(
        chat_module.memory,
        "add_ai_message",
        lambda session_id, message: calls.append(("ai", message))
    )

    async def fake_invoke(runnable, messages):
        return SimpleNamespace(tool_calls=[])

    monkeypatch.setattr(
        chat_module,
        "invoke_with_timeout",
        fake_invoke
    )

    async def fake_process(response, messages):
        return response

    monkeypatch.setattr(
        chat_module,
        "process_tool_calls",
        fake_process
    )

    async def fake_stream(messages):
        return "Hello! How can I help?"

    monkeypatch.setattr(
        chat_module,
        "stream_response",
        fake_stream
    )

    await chat_module.chat("Hi")

    assert ("user", "Hi") in calls
    assert ("ai", "Hello! How can I help?") in calls


# Test 2: Empty LLM response
@pytest.mark.asyncio
async def test_chat_empty_response(monkeypatch):

    saved_messages = []

    monkeypatch.setattr(
        chat_module.memory,
        "add_user_message",
        lambda *args: None
    )

    async def fake_prepare(session_id, llm):
        return ["messages"]

    monkeypatch.setattr(
        chat_module.memory,
        "prepare_messages",
        fake_prepare
    )

    async def fake_invoke(runnable, messages):
        return SimpleNamespace(tool_calls=[])

    monkeypatch.setattr(
        chat_module,
        "invoke_with_timeout",
        fake_invoke
    )

    async def fake_process(response, messages):
        return response

    monkeypatch.setattr(
        chat_module,
        "process_tool_calls",
        fake_process
    )

    async def fake_stream(messages):
        return ""

    monkeypatch.setattr(
        chat_module,
        "stream_response",
        fake_stream
    )

    monkeypatch.setattr(
        chat_module.memory,
        "add_ai_message",
        lambda *args: saved_messages.append(args)
    )

    await chat_module.chat("Hi")

    assert saved_messages == []


# Test 3: LLM failure handling
@pytest.mark.asyncio
async def test_chat_handles_llm_error(monkeypatch, capsys):

    monkeypatch.setattr(
        chat_module.memory,
        "add_user_message",
        lambda *args: None
    )

    async def fake_prepare(session_id, llm):
        return ["messages"]

    monkeypatch.setattr(
        chat_module.memory,
        "prepare_messages",
        fake_prepare
    )

    async def fake_invoke(runnable, messages):
        raise RuntimeError("LLM unavailable")

    monkeypatch.setattr(
        chat_module,
        "invoke_with_timeout",
        fake_invoke
    )

    monkeypatch.setattr(
        chat_module,
        "handle_error",
        lambda error: "Something went wrong"
    )

    await chat_module.chat("Hi")

    captured = capsys.readouterr()

    assert "Something went wrong" in captured.out


# Test 4: Tool execution workflow
@pytest.mark.asyncio
async def test_process_tool_calls(monkeypatch):

    saved_messages = []

    first_response = SimpleNamespace(
        tool_calls=[
            {
                "name": "calculator",
                "args": {"a": 10, "b": 5},
                "id": "call_123"
            }
        ]
    )

    final_response = SimpleNamespace(tool_calls=[])

    tool_message = SimpleNamespace(content="15")

    monkeypatch.setattr(
        chat_module.memory,
        "add_message",
        lambda session_id, message: saved_messages.append(message)
    )

    async def fake_execute_tools(response):
        return [tool_message]

    monkeypatch.setattr(
        chat_module,
        "execute_tools",
        fake_execute_tools
    )

    async def fake_invoke(runnable, messages):
        return final_response

    monkeypatch.setattr(
        chat_module,
        "invoke_with_timeout",
        fake_invoke
    )

    messages = []

    result = await chat_module.process_tool_calls(
        first_response,
        messages
    )

    assert result is final_response

    assert first_response in messages
    assert tool_message in messages

    assert first_response in saved_messages
    assert tool_message in saved_messages