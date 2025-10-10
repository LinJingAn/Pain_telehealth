from sqlalchemy import create_engine, MetaData, Table, Column, Integer, BigInteger, Text, ForeignKey, TIMESTAMP
from sqlalchemy.dialects.postgresql import VARCHAR, JSONB
from sqlalchemy.orm import sessionmaker
from sqlalchemy import text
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
    Column('created_at', TIMESTAMP, default=datetime.utcnow),
    Column('patient_name', Text),
    Column('mvi_score', Integer, default=0),
    Column('red_flags', JSONB, default={})
)

chat_messages = Table('chat_messages', metadata,
    Column('id', BigInteger, primary_key=True),
    Column('session_id', BigInteger, ForeignKey('chat_sessions.id', ondelete='CASCADE')),
    Column('ts', TIMESTAMP, default=datetime.utcnow),
    Column('role', Text),
    Column('content', Text),
)
