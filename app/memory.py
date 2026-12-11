import sqlite3
import json
import tiktoken

from pathlib import Path

from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
    AIMessage,
    message_to_dict,
    messages_from_dict
)

from app.prompts import SYSTEM_PROMPT


class ConversationManager:

    def __init__(
        self,
        db_path="data/conversations.db",
        max_tokens=4000,
        response_reserve=1000,
        recent_turns=4
    ):

        self.max_tokens = max_tokens
        self.response_reserve = response_reserve
        self.recent_turns = recent_turns

        self.encoding = tiktoken.get_encoding(
            "cl100k_base"
        )

        Path(db_path).parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.conn = sqlite3.connect(
            db_path,
            timeout=30
        )

        # Enable foreign key constraints
        self.conn.execute("PRAGMA foreign_keys = ON")

        # Improve SQLite concurrency
        self.conn.execute("PRAGMA journal_mode = WAL")

        self.conn.execute("PRAGMA busy_timeout = 30000")

        self.create_tables()

    # ----------------------------------
    # 1. DATABASE INITIALIZATION
    # ----------------------------------

    def create_tables(self):

        cursor = self.conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS conversations (

                session_id TEXT PRIMARY KEY,

                summary TEXT DEFAULT '',

                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS messages (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                session_id TEXT NOT NULL,

                message TEXT NOT NULL,

                FOREIGN KEY(session_id)
                REFERENCES conversations(session_id)
                ON DELETE CASCADE
            )
        """)

        self.conn.commit()

    # ----------------------------------
    # 2. CREATE SESSION
    # ----------------------------------

    def create_session(self, session_id):

        cursor = self.conn.cursor()

        cursor.execute("""
            INSERT OR IGNORE INTO conversations
            (session_id, summary)
            VALUES (?, '')
        """, (session_id,))

        self.conn.commit()

    # ----------------------------------
    # 3. GET SUMMARY
    # ----------------------------------

    def get_summary(self, session_id):

        self.create_session(session_id)

        cursor = self.conn.cursor()

        cursor.execute("""
            SELECT summary
            FROM conversations
            WHERE session_id = ?
        """, (session_id,))

        result = cursor.fetchone()

        return result[0] if result else ""

    # ----------------------------------
    # 4. UPDATE SUMMARY
    # ----------------------------------

    def update_summary(self, session_id, summary):

        self.create_session(session_id)

        cursor = self.conn.cursor()

        cursor.execute("""
            UPDATE conversations

            SET summary = ?,
                updated_at = CURRENT_TIMESTAMP

            WHERE session_id = ?
        """, (summary, session_id))

        self.conn.commit()

    # ----------------------------------
    # 5. GET HISTORY
    # ----------------------------------

    def get_history(self, session_id):

        self.create_session(session_id)

        cursor = self.conn.cursor()

        cursor.execute("""
            SELECT message
            FROM messages
            WHERE session_id = ?
            ORDER BY id ASC
        """, (session_id,))

        rows = cursor.fetchall()

        serialized_messages = [
            json.loads(row[0])
            for row in rows
        ]

        return messages_from_dict(
            serialized_messages
        )

    # ----------------------------------
    # 6. ADD MESSAGE
    # ----------------------------------

    def add_message(self, session_id, message):

        self.create_session(session_id)

        serialized = json.dumps(
            message_to_dict(message)
        )

        cursor = self.conn.cursor()

        cursor.execute("""
            INSERT INTO messages
            (session_id, message)
            VALUES (?, ?)
        """, (session_id, serialized))

        self.conn.commit()

    # ----------------------------------
    # 7. ADD USER MESSAGE
    # ----------------------------------

    def add_user_message(self, session_id, message):

        self.add_message(
            session_id,
            HumanMessage(content=message)
        )

    # ----------------------------------
    # 8. ADD AI MESSAGE
    # ----------------------------------

    def add_ai_message(self, session_id, message):

        self.add_message(
            session_id,
            AIMessage(content=message)
        )

    # ----------------------------------
    # 9. TOKEN COUNTING
    # ----------------------------------

    def count_tokens(self, messages):

        total_tokens = 0

        for message in messages:

            content = str(message.content)

            total_tokens += len(
                self.encoding.encode(content)
            )

            # Approximate message-format overhead
            total_tokens += 4

        return total_tokens

    # ----------------------------------
    # 10. GET COMPLETE MESSAGES
    # ----------------------------------

    def get_messages(self, session_id):

        history = self.get_history(session_id)

        summary = self.get_summary(session_id)

        messages = [
            SystemMessage(content=SYSTEM_PROMPT)
        ]

        if summary:

            messages.append(
                SystemMessage(
                    content=(
                        "Previous conversation summary:\n"
                        + summary
                    )
                )
            )

        messages.extend(history)

        return messages

    # ----------------------------------
    # 11. GROUP MESSAGES INTO TURNS
    # ----------------------------------

    def group_turns(self, messages):

        turns = []

        current_turn = []

        for message in messages:

            if isinstance(message, HumanMessage):

                if current_turn:

                    turns.append(current_turn)

                current_turn = [message]

            else:

                current_turn.append(message)

        if current_turn:

            turns.append(current_turn)

        return turns

    # ----------------------------------
    # 12. SUMMARIZE OLD MESSAGES
    # ----------------------------------

    async def summarize_messages(
        self,
        session_id,
        old_messages,
        llm
    ):

        if not old_messages:
            return ""

        old_summary = self.get_summary(session_id)

        conversation_text = "\n".join(
            f"{message.type}: {message.content}"
            for message in old_messages
        )

        prompt = f"""
        You are a conversation memory manager.

        Update the existing conversation summary.

        Existing summary:
        {old_summary}

        New conversation:
        {conversation_text}

        Instructions:

        1. Preserve important user facts.
        2. Preserve user preferences.
        3. Preserve ongoing project details.
        4. Preserve important decisions.
        5. Remove unnecessary conversational details.
        6. Do not invent information.

        Return only the updated summary.
        """

        response = await llm.ainvoke(
            [HumanMessage(content=prompt)]
        )

        summary = response.content

        if not isinstance(summary, str):
            summary = str(summary)

        self.update_summary(
            session_id,
            summary
        )

        return summary

    # ----------------------------------
    # 13. AUTOMATIC CONTEXT MANAGEMENT
    # ----------------------------------

    async def prepare_messages(
        self,
        session_id,
        llm
    ):

        history = self.get_history(session_id)

        summary = self.get_summary(session_id)

        messages = self.get_messages(session_id)

        available_tokens = (
            self.max_tokens - self.response_reserve
        )

        current_tokens = self.count_tokens(
            messages
        )

        if current_tokens <= available_tokens:

            return messages

        turns = self.group_turns(history)

        old_messages = []

        # Preserve recent conversation turns
        while len(turns) > self.recent_turns:

            remaining = turns[1:]

            remaining_messages = [
                SystemMessage(content=SYSTEM_PROMPT)
            ]

            if summary:

                remaining_messages.append(
                    SystemMessage(
                        content=(
                            "Previous conversation summary:\n"
                            + summary
                        )
                    )
                )

            for turn in remaining:

                remaining_messages.extend(turn)

            if self.count_tokens(
                remaining_messages
            ) <= available_tokens:

                break

            # Remove oldest conversation turn
            candidate = turns.pop(0)

            old_messages.extend(candidate)

            # Summarize removed messages
            summary = await self.summarize_messages(
                session_id,
                old_messages,
                llm
            )

            old_messages = []

        # Persist retained conversation history
        retained_messages = [
            message
            for turn in turns
            for message in turn
        ]

        self.replace_history(
            session_id,
            retained_messages
        )

        return self.get_messages(session_id)

    # ----------------------------------
    # 14. REPLACE HISTORY
    # ----------------------------------

    def replace_history(
        self,
        session_id,
        messages
    ):

        self.create_session(session_id)

        cursor = self.conn.cursor()

        cursor.execute("""
            DELETE FROM messages
            WHERE session_id = ?
        """, (session_id,))

        for message in messages:

            serialized = json.dumps(
                message_to_dict(message)
            )

            cursor.execute("""
                INSERT INTO messages
                (session_id, message)
                VALUES (?, ?)
            """, (session_id, serialized))

        self.conn.commit()

    # ----------------------------------
    # 15. CLEAR HISTORY
    # ----------------------------------

    def clear_history(self, session_id):

        cursor = self.conn.cursor()

        cursor.execute("""
            DELETE FROM messages
            WHERE session_id = ?
        """, (session_id,))

        cursor.execute("""
            UPDATE conversations

            SET summary = '',
                updated_at = CURRENT_TIMESTAMP

            WHERE session_id = ?
        """, (session_id,))

        self.conn.commit()

    # ----------------------------------
    # 16. CLOSE DATABASE
    # ----------------------------------

    def close(self):

        if self.conn:

            self.conn.close()

            self.conn = None