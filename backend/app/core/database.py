from typing import Optional, Dict, Any, List
import json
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
            minconn=1,
            maxconn=10,
            dsn=settings.database_url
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
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
    return hashed.decode('utf-8')


def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))


def create_user(email: str, password: str, full_name: Optional[str] = None) -> Dict[str, Any]:
    with get_db_cursor() as cur:
        cur.execute("SELECT user_id FROM users WHERE email = %s", (email,))
        if cur.fetchone():
            raise ValueError(f"User with email {email} already exists")
        
        password_hash = hash_password(password)
        
        cur.execute("""
            INSERT INTO users (email, password_hash, full_name, created_at)
            VALUES (%s, %s, %s, NOW())
            RETURNING user_id, email, full_name, created_at
        """, (email, password_hash, full_name))
        
        user = cur.fetchone()
        return dict(user)


def authenticate_user(email: str, password: str) -> Optional[Dict[str, Any]]:
    with get_db_cursor() as cur:
        cur.execute("""
            SELECT user_id, email, password_hash, full_name, created_at
            FROM users
            WHERE email = %s
        """, (email,))
        
        user = cur.fetchone()
        
        if not user:
            return None
        
        if not verify_password(password, user['password_hash']):
            return None
        
        return {
            'user_id': user['user_id'],
            'email': user['email'],
            'full_name': user['full_name'],
            'created_at': user['created_at']
        }


def get_user_by_email(email: str) -> Optional[Dict[str, Any]]:
    with get_db_cursor() as cur:
        cur.execute("""
            SELECT user_id, email, full_name, created_at
            FROM users
            WHERE email = %s
        """, (email,))
        
        user = cur.fetchone()
        return dict(user) if user else None


def get_user_by_id(user_id: str) -> Optional[Dict[str, Any]]:
    with get_db_cursor() as cur:
        cur.execute("""
            SELECT user_id, email, full_name, created_at
            FROM users
            WHERE user_id = %s
        """, (user_id,))
        
        user = cur.fetchone()
        return dict(user) if user else None


def get_or_create_user_by_email(email: str, default_password: str = "changeme123") -> str:
    user = get_user_by_email(email)
    
    if user:
        return str(user['user_id'])
    
    new_user = create_user(email, default_password)
    return str(new_user['user_id'])


def get_or_create_session(user_id: str, patient_name: Optional[str] = None) -> int:
    with get_db_cursor() as cur:
        cur.execute("""
            SELECT id FROM chat_sessions
            WHERE user_id = %s
            ORDER BY created_at DESC
            LIMIT 1
        """, (user_id,))
        
        session = cur.fetchone()
        
        if session:
            return session['id']
        
        cur.execute("""
            INSERT INTO chat_sessions (user_id, patient_name, created_at, updated_at, conversation_state)
            VALUES (%s, %s, NOW(), NOW(), '{}'::jsonb)
            RETURNING id
        """, (user_id, patient_name))
        
        new_session = cur.fetchone()
        return new_session['id']


def get_conversation_state(session_id: int) -> Dict[str, Any]:
    with get_db_cursor() as cur:
        cur.execute("""
            SELECT conversation_state
            FROM chat_sessions
            WHERE id = %s
        """, (session_id,))
        
        result = cur.fetchone()
        
        if not result:
            return {}
        
        return result['conversation_state'] or {}


def update_conversation_state(session_id: int, state: Dict[str, Any]) -> bool:
    with get_db_cursor() as cur:
        cur.execute("""
            UPDATE chat_sessions
            SET conversation_state = %s::jsonb,
                updated_at = NOW()
            WHERE id = %s
        """, (json.dumps(state), session_id))
        
        return cur.rowcount > 0


def delete_session(session_id: int) -> bool:
    with get_db_cursor() as cur:
        cur.execute("""
            DELETE FROM chat_sessions
            WHERE id = %s
        """, (session_id,))
        
        return cur.rowcount > 0


def save_message(
    session_id: int,
    role: str,
    content: str,
    metadata: Optional[Dict[str, Any]] = None
) -> int:
    with get_db_cursor() as cur:
        cur.execute("""
            INSERT INTO chat_messages (session_id, role, content, metadata, created_at)
            VALUES (%s, %s, %s, %s::jsonb, NOW())
            RETURNING message_id
        """, (session_id, role, content, json.dumps(metadata or {})))
        
        result = cur.fetchone()
        return result['message_id']


def get_conversation_history(
    session_id: int,
    limit: int = 10
) -> List[Dict[str, Any]]:
    with get_db_cursor() as cur:
        cur.execute("""
            SELECT role, content, created_at
            FROM chat_messages
            WHERE session_id = %s
            ORDER BY created_at DESC
            LIMIT %s
        """, (session_id, limit))
        
        messages = cur.fetchall()
        return [dict(msg) for msg in reversed(messages)]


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
        user_count = cur.fetchone()['count']
        
        cur.execute("SELECT COUNT(*) as count FROM chat_sessions")
        session_count = cur.fetchone()['count']
        
        cur.execute("SELECT COUNT(*) as count FROM chat_messages")
        message_count = cur.fetchone()['count']
        
        cur.execute("SELECT COUNT(*) as count FROM clinical_kb")
        kb_count = cur.fetchone()['count']
        
        return {
            'users': user_count,
            'sessions': session_count,
            'messages': message_count,
            'clinical_knowledge': kb_count,
            'database': 'PostgreSQL',
            'status': 'connected'
        }

