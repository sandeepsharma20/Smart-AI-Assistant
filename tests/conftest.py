import pytest

from app.memory import ConversationManager


@pytest.fixture
def memory(tmp_path):

    db_path = tmp_path / "test_conversations.db"

    manager = ConversationManager(
        db_path=str(db_path)
    )

    yield manager

    manager.close()