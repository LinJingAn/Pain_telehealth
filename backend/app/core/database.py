"""
Pain Telehealth - Database Layer (Supabase)
All database operations using Supabase Python client
"""
from typing import Optional, Dict, Any, List
from datetime import datetime
import json

from app.core.supabase_client import get_supabase_client, get_supabase_admin_client


# ============================================================================
# Database Client
# ============================================================================

def get_db():
    """
    Get Supabase client for database operations.
    This is a dependency injection function for FastAPI.
    """
    return get_supabase_client()


def get_admin_db():
    """
    Get Supabase admin client for privileged operations.
    Use with caution - has full database access.
    """
    return get_supabase_admin_client()


# ============================================================================
# User Operations
# ============================================================================

def get_or_create_user(db, email: str) -> str:
    """
    Get or create user by email.
    
    Note: This uses Supabase Auth, not the users table directly.
    See supabase_client.py for implementation.
    
    Args:
        db: Supabase client (not used, kept for compatibility)
        email: User email address
        
    Returns:
        User ID (UUID as string)
    """
    from app.core.supabase_client import get_or_create_user_by_email
    return get_or_create_user_by_email(email)


# ============================================================================
# Session Operations
# ============================================================================

def get_or_create_session(db, user_id: str) -> int:
    """
    Get or create chat session for user.
    Returns the latest session or creates a new one.
    
    Args:
        db: Supabase client (not used, kept for compatibility)
        user_id: User ID (UUID)
        
    Returns:
        Session ID (integer)
    """
    # Use admin client to bypass RLS for server-side operations
    supabase = get_supabase_admin_client()
    
    # Try to get latest session for user
    result = supabase.table('chat_sessions') \
        .select('session_id') \
        .eq('user_id', user_id) \
        .order('created_at', desc=True) \
        .limit(1) \
        .execute()
    
    if result.data and len(result.data) > 0:
        return result.data[0]['session_id']
    
    # Create new session (use session_state to match schema)
    new_session = supabase.table('chat_sessions') \
        .insert({
            'user_id': user_id,
            'session_state': {}
        }) \
        .execute()
    
    return new_session.data[0]['session_id']


def get_conversation_state(db, session_id: int) -> Dict[str, Any]:
    """
    Get conversation state for a session.
    
    Args:
        db: Supabase client (not used, kept for compatibility)
        session_id: Session ID
        
    Returns:
        Conversation state dictionary
    """
    # Use admin client for server-side operations
    supabase = get_supabase_admin_client()
    
    result = supabase.table('chat_sessions') \
        .select('session_state') \
        .eq('session_id', session_id) \
        .single() \
        .execute()
    
    if result.data:
        state = result.data.get('session_state', {})
        # Ensure state is a dict
        if isinstance(state, str):
            state = json.loads(state)
        return state or {}
    
    return {}


def update_conversation_state(db, session_id: int, state: Dict[str, Any]) -> None:
    """
    Update conversation state for a session.
    
    Args:
        db: Supabase client (not used, kept for compatibility)
        session_id: Session ID
        state: New conversation state
    """
    # Use admin client for server-side operations
    supabase = get_supabase_admin_client()
    
    supabase.table('chat_sessions') \
        .update({
            'session_state': state
        }) \
        .eq('session_id', session_id) \
        .execute()


# ============================================================================
# Message Operations
# ============================================================================

def save_message(
    db,
    session_id: int,
    role: str,
    content: str,
    metadata: Optional[Dict[str, Any]] = None
) -> int:
    """
    Save a chat message.
    
    Args:
        db: Supabase client (not used, kept for compatibility)
        session_id: Session ID
        role: Message role ('user' or 'assistant')
        content: Message content
        metadata: Optional metadata (ignored, schema doesn't have this column)
        
    Returns:
        Message ID
    """
    # Use admin client for server-side operations
    supabase = get_supabase_admin_client()
    
    result = supabase.table('chat_messages') \
        .insert({
            'session_id': session_id,
            'role': role,
            'content': content
        }) \
        .execute()
    
    return result.data[0]['id']


def get_conversation_history(
    db,
    session_id: int,
    limit: int = 20
) -> List[Dict[str, Any]]:
    """
    Get conversation history for a session.
    
    Args:
        db: Supabase client (not used, kept for compatibility)
        session_id: Session ID
        limit: Maximum number of messages to return
        
    Returns:
        List of messages (oldest first) with 'text' field for frontend compatibility
    """
    # Use admin client for server-side operations
    supabase = get_supabase_admin_client()
    
    result = supabase.table('chat_messages') \
        .select('role, content, created_at') \
        .eq('session_id', session_id) \
        .order('created_at', desc=False) \
        .limit(limit) \
        .execute()
    
    # Map 'content' to 'text' for frontend compatibility
    if result.data:
        return [
            {
                'role': msg['role'],
                'text': msg['content'],  # Map content → text
                'created_at': msg['created_at']
            }
            for msg in result.data
        ]
    
    return []


# ============================================================================
# Admin Operations (for debugging/monitoring)
# ============================================================================

def get_session_info(session_id: int) -> Optional[Dict[str, Any]]:
    """
    Get full session information (admin only).
    
    Args:
        session_id: Session ID
        
    Returns:
        Session info or None
    """
    supabase = get_supabase_admin_client()
    
    result = supabase.table('chat_sessions') \
        .select('*') \
        .eq('session_id', session_id) \
        .single() \
        .execute()
    
    return result.data if result.data else None


def get_user_sessions(user_id: str) -> List[Dict[str, Any]]:
    """
    Get all sessions for a user (admin only).
    
    Args:
        user_id: User ID (UUID)
        
    Returns:
        List of sessions
    """
    supabase = get_supabase_admin_client()
    
    result = supabase.table('chat_sessions') \
        .select('*') \
        .eq('user_id', user_id) \
        .order('created_at', desc=True) \
        .execute()
    
    return result.data if result.data else []


def delete_session(session_id: int) -> bool:
    """
    Delete a session and all its messages (admin only).
    
    Args:
        session_id: Session ID
        
    Returns:
        True if successful
    """
    supabase = get_supabase_admin_client()
    
    # Delete messages first (cascade should handle this, but being explicit)
    supabase.table('chat_messages') \
        .delete() \
        .eq('session_id', session_id) \
        .execute()
    
    # Delete session
    supabase.table('chat_sessions') \
        .delete() \
        .eq('session_id', session_id) \
        .execute()
    
    return True


# ============================================================================
# Legacy Compatibility (for existing code)
# ============================================================================

# These are kept for backward compatibility with existing code
# that expects SQLAlchemy session objects

class SupabaseSessionWrapper:
    """
    Wrapper to make Supabase client compatible with SQLAlchemy-style code.
    This allows gradual migration of existing code.
    """
    
    def __init__(self):
        self.client = get_supabase_client()
    
    def execute(self, *args, **kwargs):
        """Compatibility method - not used with Supabase"""
        raise NotImplementedError("Use Supabase client methods directly")
    
    def commit(self):
        """Compatibility method - Supabase auto-commits"""
        pass
    
    def rollback(self):
        """Compatibility method - not supported in Supabase client"""
        pass
    
    def close(self):
        """Compatibility method - Supabase client is stateless"""
        pass


# ============================================================================
# Database Initialization
# ============================================================================

def init_database():
    """
    Initialize database schema in Supabase.
    
    Note: Supabase schema should be created via SQL migrations or dashboard.
    This function is kept for compatibility but does nothing.
    """
    print("Database initialization skipped - use Supabase dashboard or SQL migrations")
    print("Schema file: sql/schema.sql")


def check_database_connection() -> bool:
    """
    Check if Supabase connection is working.
    
    Returns:
        True if connection is successful
    """
    try:
        supabase = get_supabase_admin_client()
        # Try a simple query
        result = supabase.table('chat_sessions').select('session_id').limit(1).execute()
        return True
    except Exception as e:
        print(f"Database connection error: {e}")
        return False


# ============================================================================
# Export commonly used functions
# ============================================================================

__all__ = [
    'get_db',
    'get_admin_db',
    'get_or_create_user',
    'get_or_create_session',
    'get_conversation_state',
    'update_conversation_state',
    'save_message',
    'get_conversation_history',
    'get_session_info',
    'get_user_sessions',
    'delete_session',
    'check_database_connection',
]
