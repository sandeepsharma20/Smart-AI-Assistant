from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
    AIMessage
)

from app.prompts import SYSTEM_PROMPT

  
class ConversationManager:

    def __init__(self):

        self.conversations = {}

    def get_history(self, session_id):

        if session_id not in self.conversations:

            self.conversations[session_id] = []

        return self.conversations[session_id]

    def add_user_message(self, session_id, message):

        history = self.get_history(session_id)

        history.append(
            HumanMessage(content=message)
        )

    def add_ai_message(self, session_id, message):

        history = self.get_history(session_id)

        history.append(
            AIMessage(content=message)
        )

    def get_messages(self, session_id):

        history = self.get_history(session_id)

        return [
            SystemMessage(content=SYSTEM_PROMPT),
            *history
        ]

    def clear_history(self, session_id):

        self.conversations[session_id] = []