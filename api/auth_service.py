import os
import sqlite3
import uuid
import jwt

from pathlib import Path
from datetime import datetime, timedelta, timezone
from contextlib import contextmanager

from dotenv import load_dotenv
from pwdlib import PasswordHash


load_dotenv()


# ==========================================
# JWT CONFIGURATION
# ==========================================

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")

JWT_ALGORITHM = os.getenv(
    "JWT_ALGORITHM",
    "HS256"
)

try:
    ACCESS_TOKEN_EXPIRE_MINUTES = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
    )
except ValueError:
    raise RuntimeError(
        "ACCESS_TOKEN_EXPIRE_MINUTES must be an integer."
    )

if JWT_ALGORITHM != "HS256":
    raise RuntimeError(
        "Only HS256 JWT algorithm is supported."
    )

if not JWT_SECRET_KEY or len(JWT_SECRET_KEY) < 32:
    raise RuntimeError(
        "A JWT_SECRET_KEY of at least 32 characters is required."
    )

if ACCESS_TOKEN_EXPIRE_MINUTES <= 0:
    raise RuntimeError(
        "ACCESS_TOKEN_EXPIRE_MINUTES must be greater than zero."
    )


# ==========================================
# PASSWORD HASHING
# ==========================================

password_hash = PasswordHash.recommended()


# ==========================================
# AUTH SERVICE
# ==========================================

class AuthService:

    def __init__(self, db_path="data/auth.db"):

        self.db_path = Path(db_path)

        self.db_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.initialize_database()

    # ======================================
    # DATABASE CONNECTION
    # ======================================

    @contextmanager
    def get_connection(self):

        conn = sqlite3.connect(
            self.db_path,
            timeout=30
        )

        conn.row_factory = sqlite3.Row

        try:

            conn.execute("PRAGMA foreign_keys = ON")
            conn.execute("PRAGMA busy_timeout = 30000")

            yield conn

            conn.commit()

        except Exception:

            conn.rollback()
            raise

        finally:

            conn.close()

    # ======================================
    # DATABASE INITIALIZATION
    # ======================================

    def initialize_database(self):

        with self.get_connection() as conn:

            # Users table

            conn.execute("""
                CREATE TABLE IF NOT EXISTS users (

                    id TEXT PRIMARY KEY,

                    email TEXT UNIQUE NOT NULL,

                    password_hash TEXT NOT NULL,

                    created_at TEXT NOT NULL

                )
            """)

            # User sessions table

            conn.execute("""
                CREATE TABLE IF NOT EXISTS user_sessions (

                    session_id TEXT PRIMARY KEY,

                    user_id TEXT NOT NULL,

                    created_at TEXT NOT NULL,

                    title TEXT NOT NULL DEFAULT 'New chat',

                    updated_at TEXT,

                    FOREIGN KEY(user_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE

                )
            """)

            # ==================================
            # DATABASE MIGRATION
            # ==================================

            columns = {
                row["name"]
                for row in conn.execute(
                    "PRAGMA table_info(user_sessions)"
                ).fetchall()
            }

            if "title" not in columns:

                conn.execute("""
                    ALTER TABLE user_sessions

                    ADD COLUMN title TEXT NOT NULL
                    DEFAULT 'New chat'
                """)

            if "updated_at" not in columns:

                conn.execute("""
                    ALTER TABLE user_sessions

                    ADD COLUMN updated_at TEXT
                """)

            # Backfill existing records.

            conn.execute("""
                UPDATE user_sessions

                SET updated_at = created_at

                WHERE updated_at IS NULL
            """)

            # ==================================
            # DATABASE INDEXES
            # ==================================

            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_sessions_user

                ON user_sessions(user_id)
            """)

            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_sessions_updated

                ON user_sessions(user_id, updated_at)
            """)

    # ======================================
    # REGISTER USER
    # ======================================

    def create_user(self, email, password):

        email = email.strip().lower()

        if not email or not password:
            raise ValueError(
                "Email and password are required."
            )

        if len(password) < 8:
            raise ValueError(
                "Password must contain at least 8 characters."
            )

        if len(password) > 128:
            raise ValueError(
                "Password cannot exceed 128 characters."
            )

        hashed_password = password_hash.hash(password)

        user_id = str(uuid.uuid4())

        created_at = datetime.now(
            timezone.utc
        ).isoformat()

        try:

            with self.get_connection() as conn:

                conn.execute(
                    """
                    INSERT INTO users (
                        id,
                        email,
                        password_hash,
                        created_at
                    )

                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        user_id,
                        email,
                        hashed_password,
                        created_at
                    )
                )

        except sqlite3.IntegrityError:

            raise ValueError(
                "An account with this email already exists."
            )

        return {
            "id": user_id,
            "email": email,
            "created_at": created_at
        }

    # ======================================
    # GET USER BY EMAIL
    # ======================================

    def get_user_by_email(self, email):

        with self.get_connection() as conn:

            user = conn.execute(
                """
                SELECT *

                FROM users

                WHERE email = ?
                """,
                (email.strip().lower(),)
            ).fetchone()

        return dict(user) if user else None

    # ======================================
    # GET USER BY ID
    # ======================================

    def get_user_by_id(self, user_id):

        with self.get_connection() as conn:

            user = conn.execute(
                """
                SELECT
                    id,
                    email,
                    created_at

                FROM users

                WHERE id = ?
                """,
                (user_id,)
            ).fetchone()

        return dict(user) if user else None

    # ======================================
    # VERIFY PASSWORD
    # ======================================

    def verify_password(
        self,
        plain_password,
        hashed_password
    ):

        try:

            return password_hash.verify(
                plain_password,
                hashed_password
            )

        except Exception:

            return False

    # ======================================
    # CREATE JWT ACCESS TOKEN
    # ======================================

    def create_access_token(self, user_id):

        now = datetime.now(timezone.utc)

        expires_at = now + timedelta(
            minutes=ACCESS_TOKEN_EXPIRE_MINUTES
        )

        payload = {
            "sub": user_id,
            "iat": now,
            "exp": expires_at
        }

        token = jwt.encode(
            payload,
            JWT_SECRET_KEY,
            algorithm=JWT_ALGORITHM
        )

        return token

    # ======================================
    # DECODE JWT ACCESS TOKEN
    # ======================================

    def decode_access_token(self, token):

        payload = jwt.decode(
            token,
            JWT_SECRET_KEY,
            algorithms=[JWT_ALGORITHM],
            options={
                "require": [
                    "sub",
                    "iat",
                    "exp"
                ]
            }
        )

        return payload

    # ======================================
    # CREATE CONVERSATION SESSION
    # ======================================

    def create_session(self, user_id):

        session_id = str(uuid.uuid4())

        created_at = datetime.now(
            timezone.utc
        ).isoformat()

        with self.get_connection() as conn:

            # Ensure the user exists.

            user = conn.execute(
                """
                SELECT id

                FROM users

                WHERE id = ?
                """,
                (user_id,)
            ).fetchone()

            if not user:

                raise ValueError(
                    "User does not exist."
                )

            conn.execute(
                """
                INSERT INTO user_sessions (

                    session_id,
                    user_id,
                    created_at,
                    title,
                    updated_at

                )

                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    user_id,
                    created_at,
                    "New chat",
                    created_at
                )
            )

        return session_id

    # ======================================
    # VERIFY SESSION OWNERSHIP
    # ======================================

    def verify_session_owner(
        self,
        user_id,
        session_id
    ):

        with self.get_connection() as conn:

            session = conn.execute(
                """
                SELECT 1

                FROM user_sessions

                WHERE session_id = ?

                AND user_id = ?
                """,
                (
                    session_id,
                    user_id
                )
            ).fetchone()

        return session is not None

    # ======================================
    # GET ALL USER CONVERSATIONS
    # ======================================

    def get_user_sessions(self, user_id):

        with self.get_connection() as conn:

            sessions = conn.execute(
                """
                SELECT

                    session_id,

                    title,

                    created_at,

                    updated_at

                FROM user_sessions

                WHERE user_id = ?

                ORDER BY
                    updated_at DESC,
                    created_at DESC
                """,
                (user_id,)
            ).fetchall()

        return [
            dict(session)
            for session in sessions
        ]

    # ======================================
    # UPDATE CONVERSATION ACTIVITY
    # ======================================

    def update_session_activity(
        self,
        user_id,
        session_id,
        message
    ):

        updated_at = datetime.now(
            timezone.utc
        ).isoformat()

        # Generate title from first message.

        title = " ".join(
            message.strip().split()
        )

        title = title[:50].strip()

        if not title:
            title = "New chat"

        with self.get_connection() as conn:

            conn.execute(
                """
                UPDATE user_sessions

                SET

                    title = CASE

                        WHEN title = 'New chat'
                        THEN ?

                        ELSE title

                    END,

                    updated_at = ?

                WHERE session_id = ?

                AND user_id = ?
                """,
                (
                    title,
                    updated_at,
                    session_id,
                    user_id
                )
            )

    # ======================================
    # DELETE CONVERSATION SESSION
    # ======================================

    def delete_session(
        self,
        user_id,
        session_id
    ):

        with self.get_connection() as conn:

            cursor = conn.execute(
                """
                DELETE FROM user_sessions

                WHERE session_id = ?

                AND user_id = ?
                """,
                (
                    session_id,
                    user_id
                )
            )

        return cursor.rowcount > 0


# ==========================================
# SINGLETON INSTANCE
# ==========================================

auth_service = AuthService()