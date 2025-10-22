#!/usr/bin/env python3
"""Apply database migrations from schema.sql"""

import psycopg2
from app.core.config import settings

def apply_migrations():
    """Read and execute schema.sql"""
    print("Connecting to database...")
    
    # Build connection string
    conn_params = {
        'host': settings.db_host,
        'port': settings.db_port,
        'dbname': settings.db_name,
        'user': settings.db_user,
        'password': settings.db_pass
    }
    
    try:
        conn = psycopg2.connect(**conn_params)
        conn.autocommit = True
        cursor = conn.cursor()
        
        print(f"Connected to database: {settings.db_name}")
        
        # Read schema.sql
        print("\nReading sql/schema.sql...")
        with open('sql/schema.sql', 'r', encoding='utf-8') as f:
            sql = f.read()
        
        print("Executing migrations...")
        cursor.execute(sql)
        
        print("\n[OK] Migrations applied successfully!")
        
        # Verify tables
        print("\nVerifying tables...")
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public' 
            AND table_name IN ('users', 'chat_sessions', 'chat_messages')
            ORDER BY table_name
        """)
        tables = cursor.fetchall()
        print(f"Found tables: {[t[0] for t in tables]}")
        
        # Verify users table columns
        cursor.execute("""
            SELECT column_name, data_type 
            FROM information_schema.columns 
            WHERE table_name = 'users'
            ORDER BY ordinal_position
        """)
        user_cols = cursor.fetchall()
        print(f"\nUsers table columns:")
        for col, dtype in user_cols:
            print(f"  - {col}: {dtype}")
        
        # Verify chat_sessions columns
        cursor.execute("""
            SELECT column_name, data_type 
            FROM information_schema.columns 
            WHERE table_name = 'chat_sessions'
            ORDER BY ordinal_position
        """)
        session_cols = cursor.fetchall()
        print(f"\nChat_sessions table columns:")
        for col, dtype in session_cols:
            print(f"  - {col}: {dtype}")
        
        # Check if user_id column exists
        cursor.execute("""
            SELECT EXISTS (
                SELECT 1 
                FROM information_schema.columns 
                WHERE table_name = 'chat_sessions' 
                AND column_name = 'user_id'
            )
        """)
        has_user_id = cursor.fetchone()[0]
        
        if has_user_id:
            print("\n[OK] user_id column exists in chat_sessions!")
        else:
            print("\n[ERROR] user_id column NOT found in chat_sessions!")
        
        cursor.close()
        conn.close()
        
        print("\n[SUCCESS] Database migration complete!")
        
    except psycopg2.Error as e:
        print(f"\n[ERROR] Database error: {e}")
        return False
    except FileNotFoundError:
        print("\n[ERROR] sql/schema.sql not found!")
        print("Make sure you're running this from the backend directory.")
        return False
    except Exception as e:
        print(f"\n[ERROR] Unexpected error: {e}")
        return False
    
    return True

if __name__ == "__main__":
    print("=" * 60)
    print("Database Migration Script")
    print("=" * 60)
    apply_migrations()

