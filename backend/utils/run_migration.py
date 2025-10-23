"""
Run SQL migrations on Supabase database

This script executes SQL files against your Supabase PostgreSQL database.
"""

import sys
import os
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from sqlalchemy import create_engine, text
from app.core.config import settings


def run_sql_file(sql_file_path: str):
    """
    Execute a SQL file against the database.
    
    Args:
        sql_file_path: Path to the SQL file
    """
    sql_path = Path(sql_file_path)
    
    if not sql_path.exists():
        print(f"❌ Error: SQL file not found: {sql_file_path}")
        return False
    
    print("="*80)
    print(f"RUNNING SQL MIGRATION: {sql_path.name}")
    print("="*80)
    print(f"\nDatabase: {settings.database_url[:50]}...")
    print(f"File: {sql_file_path}")
    
    # Read SQL file
    try:
        with open(sql_path, 'r', encoding='utf-8') as f:
            sql_content = f.read()
    except Exception as e:
        print(f"\n❌ Error reading SQL file: {e}")
        return False
    
    # Execute SQL
    engine = create_engine(settings.database_url)
    
    try:
        print("\n🔄 Executing SQL...")
        
        with engine.connect() as conn:
            # Split by semicolon and execute each statement
            statements = [s.strip() for s in sql_content.split(';') if s.strip()]
            
            total = len(statements)
            executed = 0
            
            for i, statement in enumerate(statements, 1):
                # Skip comments and empty statements
                if not statement or statement.startswith('--'):
                    continue
                
                try:
                    conn.execute(text(statement))
                    executed += 1
                    print(f"  ✓ Statement {i}/{total}")
                except Exception as e:
                    # Some statements might fail if already exists (that's ok)
                    if "already exists" in str(e).lower():
                        print(f"  ⚠ Statement {i}/{total}: Already exists (skipped)")
                    else:
                        print(f"  ⚠ Statement {i}/{total}: {e}")
            
            conn.commit()
        
        print(f"\n✅ Successfully executed {executed}/{total} statements")
        print("="*80)
        return True
        
    except Exception as e:
        print(f"\n❌ Error executing SQL: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_schema_migration():
    """Run the main schema.sql file"""
    schema_path = os.path.join(
        os.path.dirname(__file__), 
        '..', 
        'sql', 
        'schema.sql'
    )
    return run_sql_file(schema_path)


if __name__ == "__main__":
    print("\n" + "="*80)
    print("SQL MIGRATION TOOL")
    print("="*80)
    
    if len(sys.argv) > 1:
        # Run specific SQL file
        sql_file = sys.argv[1]
        print(f"\nRunning custom SQL file: {sql_file}")
        success = run_sql_file(sql_file)
    else:
        # Run default schema.sql
        print("\nRunning default schema migration: backend/sql/schema.sql")
        print("\nThis will:")
        print("  1. Create all tables (if they don't exist)")
        print("  2. Add missing columns (if any)")
        print("  3. Create indexes")
        print("  4. Skip existing objects")
        
        response = input("\nProceed? (yes/no): ")
        
        if response.lower() in ['yes', 'y']:
            success = run_schema_migration()
        else:
            print("\nMigration cancelled.")
            sys.exit(0)
    
    sys.exit(0 if success else 1)

