"""
Pain Telehealth - Supabase Client
Handles Supabase authentication and database operations
"""
from supabase import create_client, Client
from typing import Optional, Dict, Any
from app.core.config import settings


# ============================================================================
# Supabase Client Singleton
# ============================================================================

_supabase_client: Optional[Client] = None


def get_supabase_client() -> Client:
    """
    Get or create Supabase client instance.
    Uses anon key by default (safe for client-side operations).
    
    Returns:
        Supabase client instance
    """
    global _supabase_client
    
    if _supabase_client is None:
        _supabase_client = create_client(
            supabase_url=settings.supabase_url,
            supabase_key=settings.supabase_key
        )
    
    return _supabase_client


def get_supabase_admin_client() -> Client:
    """
    Get Supabase client with service role key (admin operations).
    Use with caution - has full database access.
    
    Returns:
        Supabase admin client instance
    """
    service_key = settings.supabase_service_role_key or settings.supabase_key
    
    return create_client(
        supabase_url=settings.supabase_url,
        supabase_key=service_key
    )


# ============================================================================
# Authentication Helpers
# ============================================================================

def sign_in_with_otp(email: str) -> Dict[str, Any]:
    """
    Send magic link / OTP to email for passwordless login.
    
    Args:
        email: User email address
        
    Returns:
        Response from Supabase auth
    """
    supabase = get_supabase_client()
    
    response = supabase.auth.sign_in_with_otp({
        "email": email,
        "options": {
            "email_redirect_to": None,  # No redirect needed for API
        }
    })
    
    return response


def verify_otp(email: str, token: str) -> Dict[str, Any]:
    """
    Verify OTP token sent to email.
    
    Args:
        email: User email address
        token: OTP token from email
        
    Returns:
        Session data with access token
    """
    supabase = get_supabase_client()
    
    response = supabase.auth.verify_otp({
        "email": email,
        "token": token,
        "type": "email"
    })
    
    return response


def get_user_from_token(access_token: str) -> Optional[Dict[str, Any]]:
    """
    Get user info from access token.
    
    Args:
        access_token: JWT access token from Supabase
        
    Returns:
        User data or None if invalid
    """
    try:
        supabase = get_supabase_client()
        
        # Set the session
        supabase.auth.set_session(access_token, access_token)
        
        # Get user
        user = supabase.auth.get_user(access_token)
        
        return user.user if user else None
    
    except Exception as e:
        print(f"Error getting user from token: {e}")
        return None


def sign_out(access_token: str) -> bool:
    """
    Sign out user (invalidate token).
    
    Args:
        access_token: JWT access token
        
    Returns:
        True if successful
    """
    try:
        supabase = get_supabase_client()
        supabase.auth.set_session(access_token, access_token)
        supabase.auth.sign_out()
        return True
    
    except Exception as e:
        print(f"Error signing out: {e}")
        return False


# ============================================================================
# Email-Only Flow (Simplified - No OTP)
# ============================================================================

def get_or_create_user_by_email(email: str) -> str:
    """
    Get or create user in Supabase Auth by email only.
    This is a simplified flow that doesn't require OTP verification.
    
    Note: This uses admin client to bypass auth requirements.
    Only use for trusted email flows (like HubSpot style).
    
    Args:
        email: User email address
        
    Returns:
        User ID (UUID)
    """
    supabase_admin = get_supabase_admin_client()
    
    try:
        # Try to get user by email using admin API
        response = supabase_admin.auth.admin.list_users()
        
        # Find user with matching email
        for user in response:
            if user.email == email.lower():
                user_id = user.id
                
                # Ensure user exists in users table (for foreign key constraint)
                users_check = supabase_admin.table('users').select('user_id').eq('user_id', user_id).execute()
                
                if not users_check.data or len(users_check.data) == 0:
                    # User exists in Auth but not in users table - insert them
                    print(f"User {user_id} exists in Auth but not in users table, inserting...")
                    supabase_admin.table('users').insert({
                        "user_id": user_id,
                        "email": email.lower()
                    }).execute()
                
                return user_id
        
        # User doesn't exist, create new one
        # Using admin API to create user without password
        print(f"Creating new user for email: {email}")
        new_user = supabase_admin.auth.admin.create_user({
            "email": email.lower(),
            "email_confirm": True,  # Auto-confirm email
            "user_metadata": {
                "source": "pain_telehealth",
                "created_via": "email_flow"
            }
        })
        
        user_id = new_user.user.id
        print(f"Created user in Auth with ID: {user_id}")
        
        # Also insert into users table (for foreign key constraint)
        insert_result = supabase_admin.table('users').insert({
            "user_id": user_id,
            "email": email.lower()
        }).execute()
        
        print(f"Inserted user into users table: {insert_result.data}")
        
        return user_id
    
    except Exception as e:
        print(f"Error in get_or_create_user_by_email: {e}")
        raise


# ============================================================================
# Session Management
# ============================================================================

def create_anonymous_session() -> Dict[str, Any]:
    """
    Create anonymous session for users who don't want to provide email.
    
    Returns:
        Anonymous session data
    """
    supabase = get_supabase_client()
    
    response = supabase.auth.sign_in_anonymously()
    
    return response

