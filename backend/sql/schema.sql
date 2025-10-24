-- ======================================================================
-- Pain Telehealth Database Schema (Supabase-Compatible)
-- ======================================================================

-- ----------------------------------------------------------------------
-- Extensions
-- ----------------------------------------------------------------------
CREATE EXTENSION IF NOT EXISTS citext;
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS vector;

-- ----------------------------------------------------------------------
-- Users (must come first for FK dependencies)
-- ----------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
  user_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  email CITEXT UNIQUE NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ----------------------------------------------------------------------
-- Treatment Cards
-- ----------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS treatment_cards (
    id SERIAL PRIMARY KEY,
    card_id VARCHAR(64),
    tratamento TEXT,
    foco TEXT,
    gatilho_primario TEXT,
    instrucao_a TEXT,
    pergunta_guia_a TEXT,
    instrucao_b TEXT,
    pergunta_guia_b TEXT,
    metas_smart TEXT
);

-- ----------------------------------------------------------------------
-- Clinical Knowledge Base
-- ----------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS clinical_kb (
    id BIGSERIAL PRIMARY KEY,
    title TEXT,
    source_path TEXT,
    page_no INT,
    chunk_index INT,
    content TEXT,
    embedding VECTOR(1536),  -- OpenAI text-embedding-3-small dimension
    meta JSONB DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_clinical_kb_embedding
    ON clinical_kb USING ivfflat (embedding vector_cosine_ops)
    WITH (lists = 100);

CREATE INDEX IF NOT EXISTS idx_clinical_kb_source
    ON clinical_kb (source_path);

-- ----------------------------------------------------------------------
-- Chat Sessions and Messages
-- ----------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS chat_sessions (
    id BIGSERIAL PRIMARY KEY,
    created_at TIMESTAMPTZ DEFAULT now(),
    patient_name TEXT,
    mvi_score INT DEFAULT 0,
    red_flags JSONB DEFAULT '{}'::jsonb,
    user_id UUID REFERENCES users(user_id) ON DELETE CASCADE,
    session_state JSONB DEFAULT '{}'::jsonb
);

CREATE TABLE IF NOT EXISTS chat_messages (
    id BIGSERIAL PRIMARY KEY,
    session_id BIGINT REFERENCES chat_sessions(id) ON DELETE CASCADE,
    ts TIMESTAMPTZ DEFAULT now(),
    role TEXT,
    content TEXT,
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_chat_sessions_user_created
    ON chat_sessions (user_id, created_at DESC);

CREATE INDEX IF NOT EXISTS ix_chat_messages_session_time
    ON chat_messages (session_id, created_at ASC);

-- ----------------------------------------------------------------------
-- Narrative Catalog
-- ----------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS narratives (
    id SERIAL PRIMARY KEY,
    narrative_id VARCHAR(64) UNIQUE NOT NULL,  -- e.g., 'N01', 'N02'
    title TEXT NOT NULL,
    description TEXT,
    category VARCHAR(128),
    created_at TIMESTAMPTZ DEFAULT now()
);

-- ----------------------------------------------------------------------
-- SMART Goals
-- ----------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS smart_goals (
    id BIGSERIAL PRIMARY KEY,
    session_id BIGINT REFERENCES chat_sessions(id) ON DELETE CASCADE,
    treatment_id VARCHAR(64),
    narrative_id VARCHAR(64),
    goal_text TEXT NOT NULL,
    specific TEXT,
    measurable TEXT,
    achievable TEXT,
    relevant TEXT,
    time_bound TEXT,
    status VARCHAR(32) DEFAULT 'active',  -- active, completed, abandoned
    created_at TIMESTAMPTZ DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_smart_goals_session
    ON smart_goals (session_id);

-- ----------------------------------------------------------------------
-- Digital Diary Entries
-- ----------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS diary_entries (
    id BIGSERIAL PRIMARY KEY,
    session_id BIGINT REFERENCES chat_sessions(id) ON DELETE CASCADE,
    entry_date DATE NOT NULL,
    pain_intensity INT CHECK (pain_intensity >= 0 AND pain_intensity <= 10),
    triggers TEXT,
    activities TEXT,
    mood VARCHAR(64),
    notes TEXT,
    sleep_quality INT CHECK (sleep_quality >= 0 AND sleep_quality <= 10),
    medication_taken BOOLEAN DEFAULT false,
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_diary_entries_session
    ON diary_entries (session_id, entry_date DESC);

-- ----------------------------------------------------------------------
-- Diary Summaries
-- ----------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS diary_summaries (
    id BIGSERIAL PRIMARY KEY,
    session_id BIGINT REFERENCES chat_sessions(id) ON DELETE CASCADE,
    summary_type VARCHAR(32) NOT NULL,  -- 'weekly', 'monthly'
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    avg_pain_intensity DECIMAL(3,1),
    avg_sleep_quality DECIMAL(3,1),
    total_entries INT,
    common_triggers TEXT,
    summary_text TEXT,
    motivational_message TEXT,
    created_at TIMESTAMPTZ DEFAULT now()
);

-- ----------------------------------------------------------------------
-- Motivational Messages
-- ----------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS motivational_messages (
    id SERIAL PRIMARY KEY,
    message_id VARCHAR(64) UNIQUE NOT NULL,
    context VARCHAR(128),  -- 'progress', 'struggling', 'milestone', 'general'
    message_text TEXT NOT NULL,
    language VARCHAR(8) DEFAULT 'pt',
    created_at TIMESTAMPTZ DEFAULT now()
);

-- ----------------------------------------------------------------------
-- MCR (Medical Conversation Response) Mappings
-- ----------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS mcr_mappings (
    id BIGSERIAL PRIMARY KEY,
    session_id BIGINT REFERENCES chat_sessions(id) ON DELETE CASCADE,
    message_id BIGINT REFERENCES chat_messages(id) ON DELETE CASCADE,
    narrative_id VARCHAR(64),
    treatment_id VARCHAR(64),
    confidence_score DECIMAL(3,2),
    extracted_signals JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_mcr_mappings_session
    ON mcr_mappings (session_id);
