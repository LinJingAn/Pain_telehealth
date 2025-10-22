from sqlalchemy import create_engine, MetaData, Table, Column, Integer, BigInteger, Text, ForeignKey, TIMESTAMP, Date, Boolean, DECIMAL
from sqlalchemy.dialects.postgresql import VARCHAR, JSONB, UUID
from sqlalchemy.orm import sessionmaker
from sqlalchemy import text
import sqlalchemy as sa
from app.core.config import settings
from pgvector.sqlalchemy import Vector
from datetime import datetime

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
metadata = MetaData()

def ensure_vector_extension(engine):
    """Ensure PostgreSQL vector extension is installed"""
    try:
        with engine.connect() as conn:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            conn.commit()
    except Exception as e:
        print(f"Warning: Could not ensure vector extension: {e}")

treatment_cards = Table('treatment_cards', metadata,
    Column('id', Integer, primary_key=True),
    Column('card_id', VARCHAR(64)),
    Column('tratamento', Text),
    Column('foco', Text),
    Column('gatilho_primario', Text),
    Column('instrucao_a', Text),
    Column('pergunta_guia_a', Text),
    Column('instrucao_b', Text),
    Column('pergunta_guia_b', Text),
    Column('metas_smart', Text),
)

users = Table('users', metadata,
    Column('user_id', UUID(as_uuid=False), primary_key=True, server_default=sa.text("gen_random_uuid()")),
    Column('email', Text, unique=True, nullable=False),
    Column('created_at', TIMESTAMP, server_default=sa.func.now())
)

clinical_kb = Table('clinical_kb', metadata,
    Column('id', BigInteger, primary_key=True),
    Column('title', Text),
    Column('source_path', Text),
    Column('page_no', Integer),
    Column('chunk_index', Integer),
    Column('content', Text),
    Column('embedding', Vector(settings.vector_dim)),
    Column('meta', JSONB, default={})
)

chat_sessions = Table('chat_sessions', metadata,
    Column('id', BigInteger, primary_key=True),
    Column('created_at', TIMESTAMP, server_default=sa.func.now()),
    Column('patient_name', Text),
    Column('mvi_score', Integer, default=0),
    Column('red_flags', JSONB, default={}),
    Column('user_id', UUID(as_uuid=False), ForeignKey('users.user_id', ondelete='CASCADE')),
    Column('session_state', JSONB, server_default=sa.text("'{}'::jsonb"))
)

chat_messages = Table('chat_messages', metadata,
    Column('id', BigInteger, primary_key=True),
    Column('session_id', BigInteger, ForeignKey('chat_sessions.id', ondelete='CASCADE')),
    Column('ts', TIMESTAMP, default=datetime.utcnow),
    Column('role', Text),
    Column('content', Text),
    Column('created_at', TIMESTAMP, server_default=sa.func.now())
)

narratives = Table('narratives', metadata,
    Column('id', Integer, primary_key=True),
    Column('narrative_id', VARCHAR(64), unique=True, nullable=False),
    Column('title', Text, nullable=False),
    Column('description', Text),
    Column('category', VARCHAR(128)),
    Column('created_at', TIMESTAMP, default=datetime.utcnow)
)

smart_goals = Table('smart_goals', metadata,
    Column('id', BigInteger, primary_key=True),
    Column('session_id', BigInteger, ForeignKey('chat_sessions.id', ondelete='CASCADE')),
    Column('treatment_id', VARCHAR(64)),
    Column('narrative_id', VARCHAR(64)),
    Column('goal_text', Text, nullable=False),
    Column('specific', Text),
    Column('measurable', Text),
    Column('achievable', Text),
    Column('relevant', Text),
    Column('time_bound', Text),
    Column('status', VARCHAR(32), default='active'),
    Column('created_at', TIMESTAMP, default=datetime.utcnow),
    Column('updated_at', TIMESTAMP, default=datetime.utcnow)
)

diary_entries = Table('diary_entries', metadata,
    Column('id', BigInteger, primary_key=True),
    Column('session_id', BigInteger, ForeignKey('chat_sessions.id', ondelete='CASCADE')),
    Column('entry_date', Date, nullable=False),
    Column('pain_intensity', Integer),
    Column('triggers', Text),
    Column('activities', Text),
    Column('mood', VARCHAR(64)),
    Column('notes', Text),
    Column('sleep_quality', Integer),
    Column('medication_taken', Boolean, default=False),
    Column('created_at', TIMESTAMP, default=datetime.utcnow)
)

diary_summaries = Table('diary_summaries', metadata,
    Column('id', BigInteger, primary_key=True),
    Column('session_id', BigInteger, ForeignKey('chat_sessions.id', ondelete='CASCADE')),
    Column('summary_type', VARCHAR(32), nullable=False),
    Column('start_date', Date, nullable=False),
    Column('end_date', Date, nullable=False),
    Column('avg_pain_intensity', DECIMAL(3, 1)),
    Column('avg_sleep_quality', DECIMAL(3, 1)),
    Column('total_entries', Integer),
    Column('common_triggers', Text),
    Column('summary_text', Text),
    Column('motivational_message', Text),
    Column('created_at', TIMESTAMP, default=datetime.utcnow)
)

motivational_messages = Table('motivational_messages', metadata,
    Column('id', Integer, primary_key=True),
    Column('message_id', VARCHAR(64), unique=True, nullable=False),
    Column('context', VARCHAR(128)),
    Column('message_text', Text, nullable=False),
    Column('language', VARCHAR(8), default='pt'),
    Column('created_at', TIMESTAMP, default=datetime.utcnow)
)

mcr_mappings = Table('mcr_mappings', metadata,
    Column('id', BigInteger, primary_key=True),
    Column('session_id', BigInteger, ForeignKey('chat_sessions.id', ondelete='CASCADE')),
    Column('message_id', BigInteger, ForeignKey('chat_messages.id', ondelete='CASCADE')),
    Column('narrative_id', VARCHAR(64)),
    Column('treatment_id', VARCHAR(64)),
    Column('confidence_score', DECIMAL(3, 2)),
    Column('extracted_signals', JSONB, default={}),
    Column('created_at', TIMESTAMP, default=datetime.utcnow)
)

def upsert_user_by_email(db, email: str) -> str:
    """
    Get or create a user by email. Returns user_id as string.
    """
    email_n = email.strip().lower()
    row = db.execute(sa.text("SELECT user_id FROM users WHERE email=:e"), {"e": email_n}).mappings().first()
    if row:
        return row["user_id"]
    row = db.execute(sa.text("INSERT INTO users(email) VALUES(:e) RETURNING user_id"), {"e": email_n}).mappings().first()
    db.commit()
    return row["user_id"]

def get_or_create_session_for_user(db, user_id: str) -> str:
    """
    Get the most recent session for a user or create a new one. Returns session id as string.
    """
    s = db.execute(sa.text("""
      SELECT id FROM chat_sessions WHERE user_id=:u ORDER BY created_at DESC LIMIT 1
    """), {"u": user_id}).mappings().first()
    if s:
        return s["id"]
    s = db.execute(sa.text("""
      INSERT INTO chat_sessions(user_id) VALUES(:u) RETURNING id
    """), {"u": user_id}).mappings().first()
    db.commit()
    return s["id"]
