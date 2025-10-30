from typing import Optional, Dict, Any, List, Tuple
import json
from datetime import datetime, timedelta, timezone
from psycopg2.extras import RealDictCursor
from psycopg2.pool import SimpleConnectionPool
import bcrypt
from contextlib import contextmanager

from app.core.config import settings

_connection_pool: Optional[SimpleConnectionPool] = None


def get_connection_pool() -> SimpleConnectionPool:
    global _connection_pool

    if _connection_pool is None:
        _connection_pool = SimpleConnectionPool(
            minconn=1, maxconn=10, dsn=settings.database_url
        )

    return _connection_pool


@contextmanager
def get_db_connection():
    pool = get_connection_pool()
    conn = pool.getconn()

    try:
        yield conn
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        pool.putconn(conn)


@contextmanager
def get_db_cursor(cursor_factory=RealDictCursor):
    with get_db_connection() as conn:
        cursor = conn.cursor(cursor_factory=cursor_factory)
        try:
            yield cursor
        finally:
            cursor.close()


def hash_password(password: str) -> str:
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))


def create_user(email: str, password: str) -> Dict[str, Any]:
    with get_db_cursor() as cur:
        cur.execute("SELECT user_id FROM users WHERE email = %s", (email,))
        if cur.fetchone():
            raise ValueError(f"User with email {email} already exists")

        password_hash = hash_password(password)

        cur.execute(
            """
            INSERT INTO users (email, created_at)
            VALUES (%s, NOW())
            RETURNING user_id, email, created_at
        """,
            (email,),
        )

        user = cur.fetchone()
        return dict(user)


def authenticate_user(email: str, password: str) -> Optional[Dict[str, Any]]:
    with get_db_cursor() as cur:
        cur.execute(
            """
            SELECT user_id, email, created_at
            FROM users
            WHERE email = %s
        """,
            (email,),
        )

        user = cur.fetchone()

        if not user:
            return None

        return {
            "user_id": user["user_id"],
            "email": user["email"],
            "created_at": user["created_at"],
        }


def get_user_by_email(email: str) -> Optional[Dict[str, Any]]:
    with get_db_cursor() as cur:
        cur.execute(
            """
            SELECT user_id, email, email_verified, created_at
            FROM users
            WHERE email = %s
        """,
            (email,),
        )

        user = cur.fetchone()
        return dict(user) if user else None


def get_user_by_id(user_id: str) -> Optional[Dict[str, Any]]:
    with get_db_cursor() as cur:
        cur.execute(
            """
            SELECT user_id, email, email_verified, created_at
            FROM users
            WHERE user_id = %s
        """,
            (user_id,),
        )

        user = cur.fetchone()
        return dict(user) if user else None


def get_or_create_user_by_email(
    email: str, default_password: str = "changeme123"
) -> str:
    user = get_user_by_email(email)

    if user:
        return str(user["user_id"])

    new_user = create_user(email, default_password)
    return str(new_user["user_id"])


def get_or_create_session(user_id: str) -> int:
    with get_db_cursor() as cur:
        cur.execute(
            """
            SELECT id FROM chat_sessions
            WHERE user_id = %s
            ORDER BY created_at DESC
            LIMIT 1
        """,
            (user_id,),
        )

        session = cur.fetchone()

        if session:
            return session["id"]

        cur.execute(
            """
            INSERT INTO chat_sessions (user_id, created_at, updated_at, conversation_state)
            VALUES (%s, NOW(), NOW(), '{}'::jsonb)
            RETURNING id
        """,
            (user_id,),
        )

        new_session = cur.fetchone()
        return new_session["id"]


def get_conversation_state(session_id: int) -> Dict[str, Any]:
    with get_db_cursor() as cur:
        cur.execute(
            """
            SELECT conversation_state
            FROM chat_sessions
            WHERE id = %s
        """,
            (session_id,),
        )

        result = cur.fetchone()

        if not result:
            return {}

        return result["conversation_state"] or {}


def update_conversation_state(session_id: int, state: Dict[str, Any]) -> bool:
    with get_db_cursor() as cur:
        cur.execute(
            """
            UPDATE chat_sessions
            SET conversation_state = %s::jsonb,
                updated_at = NOW()
            WHERE id = %s
        """,
            (json.dumps(state), session_id),
        )

        return cur.rowcount > 0


def delete_session(session_id: int) -> bool:
    """Clear session conversation history and state, but keep the session alive"""
    with get_db_cursor() as cur:
        # Clear all messages for this session
        cur.execute(
            """
            DELETE FROM chat_messages
            WHERE session_id = %s
        """,
            (session_id,),
        )
        
        # Reset conversation state to empty
        cur.execute(
            """
            UPDATE chat_sessions
            SET conversation_state = '{}'::jsonb,
                updated_at = NOW()
            WHERE id = %s
        """,
            (session_id,),
        )

        return cur.rowcount > 0


def save_message(session_id: int, role: str, content: str) -> int:
    with get_db_cursor() as cur:
        cur.execute(
            """
            INSERT INTO chat_messages (session_id, role, content, created_at)
            VALUES (%s, %s, %s, NOW())
            RETURNING id
        """,
            (session_id, role, content),
        )

        result = cur.fetchone()
        return result["id"]


def get_conversation_history(session_id: int, limit: int = 10) -> List[Dict[str, Any]]:
    with get_db_cursor() as cur:
        cur.execute(
            """
            SELECT role, content, created_at
            FROM chat_messages
            WHERE session_id = %s
            ORDER BY created_at DESC
            LIMIT %s
        """,
            (session_id, limit),
        )

        messages = cur.fetchall()
        # Convert datetime objects to strings for JSON serialization
        result = []
        for msg in reversed(messages):
            msg_dict = dict(msg)
            if msg_dict.get("created_at"):
                msg_dict["created_at"] = msg_dict["created_at"].isoformat()
            result.append(msg_dict)
        return result


def check_database_connection() -> bool:
    try:
        with get_db_cursor() as cur:
            cur.execute("SELECT 1")
        return True
    except Exception as e:
        print(f"Database connection check failed: {e}")
        return False


def get_database_stats() -> Dict[str, Any]:
    with get_db_cursor() as cur:
        cur.execute("SELECT COUNT(*) as count FROM users")
        user_count = cur.fetchone()["count"]

        cur.execute("SELECT COUNT(*) as count FROM chat_sessions")
        session_count = cur.fetchone()["count"]

        cur.execute("SELECT COUNT(*) as count FROM chat_messages")
        message_count = cur.fetchone()["count"]

        cur.execute("SELECT COUNT(*) as count FROM clinical_kb")
        kb_count = cur.fetchone()["count"]

        return {
            "users": user_count,
            "sessions": session_count,
            "messages": message_count,
            "clinical_knowledge": kb_count,
            "database": "PostgreSQL",
            "status": "connected",
        }


def create_otp_code(email: str, otp_code: str, expiry_minutes: int = 10) -> bool:
    with get_db_cursor() as cur:
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=expiry_minutes)

        cur.execute(
            """
            INSERT INTO otp_codes (email, otp_code, created_at, expires_at, used)
            VALUES (%s, %s, NOW(), %s, false)
        """,
            (email.lower(), otp_code, expires_at),
        )

        return True


def verify_otp_code(email: str, otp_code: str) -> Tuple[bool, Optional[str]]:
    with get_db_cursor() as cur:
        cur.execute(
            """
            SELECT id, expires_at, used
            FROM otp_codes
            WHERE email = %s AND otp_code = %s
            ORDER BY created_at DESC
            LIMIT 1
        """,
            (email.lower(), otp_code),
        )

        otp_record = cur.fetchone()

        if not otp_record:
            return False, "Invalid OTP code"

        if otp_record["used"]:
            return False, "OTP code already used"

        if datetime.now(timezone.utc) > otp_record["expires_at"]:
            return False, "OTP code expired"

        cur.execute(
            """
            UPDATE otp_codes
            SET used = true, used_at = NOW()
            WHERE id = %s
        """,
            (otp_record["id"],),
        )

        return True, None


def create_user_with_email(email: str) -> Dict[str, Any]:
    with get_db_cursor() as cur:
        cur.execute(
            """
            SELECT user_id, email, email_verified, created_at
            FROM users
            WHERE email = %s
        """,
            (email.lower(),),
        )

        existing_user = cur.fetchone()

        if existing_user:
            cur.execute(
                """
                UPDATE users
                SET email_verified = true
                WHERE user_id = %s
            """,
                (existing_user["user_id"],),
            )

            return {
                "user_id": existing_user["user_id"],
                "email": existing_user["email"],
                "email_verified": True,
                "created_at": existing_user["created_at"],
            }

        cur.execute(
            """
            INSERT INTO users (email, email_verified, created_at)
            VALUES (%s, true, NOW())
            RETURNING user_id, email, email_verified, created_at
        """,
            (email.lower(),),
        )

        new_user = cur.fetchone()
        return dict(new_user)


def get_user_by_email_simple(email: str) -> Optional[Dict[str, Any]]:
    with get_db_cursor() as cur:
        cur.execute(
            """
            SELECT user_id, email, email_verified, created_at
            FROM users
            WHERE email = %s
        """,
            (email.lower(),),
        )

        user = cur.fetchone()
        return dict(user) if user else None


def clean_expired_otp_codes() -> int:
    with get_db_cursor() as cur:
        cur.execute(
            """
            DELETE FROM otp_codes
            WHERE expires_at < NOW() - INTERVAL '1 day'
        """
        )

        return cur.rowcount
