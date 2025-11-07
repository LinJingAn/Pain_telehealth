import os
import sys
import argparse
import psycopg2
from typing import List, Optional

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.config import settings


def get_migration_connection():
    return psycopg2.connect(settings.database_url)


def ensure_migration_table(conn):
    with conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version VARCHAR(255) PRIMARY KEY,
                applied_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                checksum VARCHAR(64)
            );
        """)
        conn.commit()


def get_applied_migrations(conn) -> List[str]:
    with conn.cursor() as cur:
        cur.execute("SELECT version FROM schema_migrations ORDER BY version")
        return [row[0] for row in cur.fetchall()]


def get_pending_migrations(migrations_dir: str, applied: List[str]) -> List[str]:
    if not os.path.exists(migrations_dir):
        return []
    
    migration_files = [f for f in os.listdir(migrations_dir) 
                      if f.endswith('.sql') and not f.startswith('.')]
    
    migration_files.sort()
    
    pending = []
    for filename in migration_files:
        version = filename.replace('.sql', '')
        if version not in applied:
            pending.append(os.path.join(migrations_dir, filename))
    
    return pending


def apply_migration(conn, migration_file: str):
    version = os.path.basename(migration_file).replace('.sql', '')
    
    print(f"Applying migration: {version}")
    
    with open(migration_file, 'r') as f:
        migration_sql = f.read()
    
    with conn.cursor() as cur:
        cur.execute(migration_sql)
        
        cur.execute("""
            INSERT INTO schema_migrations (version, applied_at)
            VALUES (%s, now())
        """, (version,))
        
        conn.commit()
    
    print(f"✓ Migration {version} applied successfully")


def rollback_migration(conn, version: str):
    migrations_dir = os.path.join(os.path.dirname(__file__), 'migrations')
    rollback_file = os.path.join(migrations_dir, f"{version}_rollback.sql")
    
    if not os.path.exists(rollback_file):
        print(f"✗ No rollback file found for migration {version}")
        return False
    
    print(f"Rolling back migration: {version}")
    
    with open(rollback_file, 'r') as f:
        rollback_sql = f.read()
    
    with conn.cursor() as cur:
        cur.execute(rollback_sql)
        
        cur.execute("DELETE FROM schema_migrations WHERE version = %s", (version,))
        
        conn.commit()
    
    print(f"✓ Migration {version} rolled back successfully")
    return True


def list_migrations(conn):
    migrations_dir = os.path.join(os.path.dirname(__file__), 'migrations')
    applied = get_applied_migrations(conn)
    
    if not os.path.exists(migrations_dir):
        print("No migrations directory found")
        return
    
    migration_files = [f for f in os.listdir(migrations_dir) 
                      if f.endswith('.sql') and not f.startswith('.')]
    migration_files.sort()
    
    print("\nMigration Status:")
    print("-" * 50)
    
    for filename in migration_files:
        version = filename.replace('.sql', '')
        status = "✓ Applied" if version in applied else "○ Pending"
        print(f"{version:<30} {status}")
    
    print("-" * 50)
    print(f"Total: {len(migration_files)} migrations, {len(applied)} applied")


def migrate(target_version: Optional[str] = None):
    migrations_dir = os.path.join(os.path.dirname(__file__), 'migrations')
    
    conn = get_migration_connection()
    try:
        ensure_migration_table(conn)
        applied = get_applied_migrations(conn)
        
        if target_version:
            migration_file = os.path.join(migrations_dir, f"{target_version}.sql")
            if not os.path.exists(migration_file):
                print(f"✗ Migration {target_version} not found")
                return False
            
            if target_version in applied:
                print(f"✓ Migration {target_version} already applied")
                return True
            
            apply_migration(conn, migration_file)
        else:
            pending = get_pending_migrations(migrations_dir, applied)
            
            if not pending:
                print("✓ No pending migrations")
                return True
            
            print(f"Found {len(pending)} pending migrations")
            
            for migration_file in pending:
                apply_migration(conn, migration_file)
        
        print("✓ All migrations applied successfully")
        return True
        
    except Exception as e:
        print(f"✗ Migration failed: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description='Database migration tool')
    parser.add_argument('--version', help='Apply specific migration version')
    parser.add_argument('--list', action='store_true', help='List migration status')
    parser.add_argument('--rollback', help='Rollback specific migration version')
    
    args = parser.parse_args()
    
    if args.list:
        conn = get_migration_connection()
        try:
            list_migrations(conn)
        finally:
            conn.close()
    elif args.rollback:
        conn = get_migration_connection()
        try:
            rollback_migration(conn, args.rollback)
        finally:
            conn.close()
    else:
        migrate(args.version)


if __name__ == '__main__':
    main()
