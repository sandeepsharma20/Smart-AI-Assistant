from langchain_core.messages import (
    HumanMessage,
    AIMessage,
    SystemMessage
)
from app.memory import ConversationManager


def test_add_user_message(memory):

    memory.add_user_message(
        "session_1",
        "Hello"
    )

    history = memory.get_history("session_1")

    assert len(history) == 1
    assert isinstance(history[0], HumanMessage)
    assert history[0].content == "Hello"


def test_add_ai_message(memory):

    memory.add_ai_message(
        "session_1",
        "Hello! How can I help?"
    )

    history = memory.get_history("session_1")

    assert len(history) == 1
    assert isinstance(history[0], AIMessage)
    assert history[0].content == "Hello! How can I help?"


def test_message_order(memory):

    memory.add_user_message("session_1", "Hi")

    memory.add_ai_message("session_1", "Hello")

    memory.add_user_message("session_1", "How are you?")

    history = memory.get_history("session_1")

    assert len(history) == 3

    assert history[0].content == "Hi"
    assert history[1].content == "Hello"
    assert history[2].content == "How are you?"


def test_session_isolation(memory):

    memory.add_user_message(
        "session_1",
        "First user"
    )

    memory.add_user_message(
        "session_2",
        "Second user"
    )

    history_1 = memory.get_history("session_1")
    history_2 = memory.get_history("session_2")

    assert len(history_1) == 1
    assert len(history_2) == 1

    assert history_1[0].content == "First user"
    assert history_2[0].content == "Second user"


def test_token_count(memory):

    messages = [
        HumanMessage(content="Hello, how are you?"),
        AIMessage(content="I am doing well.")
    ]

    token_count = memory.count_tokens(messages)

    assert isinstance(token_count, int)
    assert token_count > 0


def test_update_summary(memory):

    memory.update_summary(
        "session_1",
        "User is learning Python."
    )

    summary = memory.get_summary("session_1")

    assert summary == "User is learning Python."


def test_replace_history(memory):

    memory.add_user_message("session_1", "Old message")

    new_messages = [
        HumanMessage(content="New question"),
        AIMessage(content="New answer")
    ]

    memory.replace_history(
        "session_1",
        new_messages
    )

    history = memory.get_history("session_1")

    assert len(history) == 2
    assert history[0].content == "New question"
    assert history[1].content == "New answer"


def test_clear_history(memory):

    memory.add_user_message("session_1", "Hello")

    memory.update_summary(
        "session_1",
        "Previous conversation"
    )

    memory.clear_history("session_1")

    history = memory.get_history("session_1")
    summary = memory.get_summary("session_1")

    assert history == []
    assert summary == ""


def test_group_turns(memory):

    messages = [
        HumanMessage(content="Question 1"),
        AIMessage(content="Answer 1"),
        HumanMessage(content="Question 2"),
        AIMessage(content="Answer 2")
    ]

    turns = memory.group_turns(messages)

    assert len(turns) == 2

    assert len(turns[0]) == 2
    assert len(turns[1]) == 2

    assert turns[0][0].content == "Question 1"
    assert turns[1][0].content == "Question 2"


def test_get_messages(memory):

    memory.add_user_message(
        "session_1",
        "Hello"
    )

    messages = memory.get_messages("session_1")

    assert isinstance(messages[0], SystemMessage)
    assert isinstance(messages[1], HumanMessage)

    assert messages[1].content == "Hello"


def test_database_persistence(tmp_path):

    db_path = tmp_path / "persistent_test.db"

    manager = ConversationManager(
        db_path=str(db_path)
    )

    manager.add_user_message(
        "session_1",
        "Persistent message"
    )

    manager.close()

    # Reopen the same database
    manager = ConversationManager(
        db_path=str(db_path)
    )

    history = manager.get_history("session_1")

    assert len(history) == 1
    assert history[0].content == "Persistent message"

    manager.close()