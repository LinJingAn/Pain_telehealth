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
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'vector') THEN
        RAISE EXCEPTION 'pgvector extension missing. Run: CREATE EXTENSION vector;';
    END IF;
END$$;
CREATE TABLE IF NOT EXISTS clinical_kb (
    id BIGSERIAL PRIMARY KEY,
    title TEXT,
    source_path TEXT,
    page_no INT,
    chunk_index INT,
    content TEXT,
    embedding VECTOR(1024),
    meta JSONB DEFAULT '{}'::jsonb
);
CREATE INDEX IF NOT EXISTS idx_clinical_kb_embedding ON clinical_kb USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);
CREATE INDEX IF NOT EXISTS idx_clinical_kb_source ON clinical_kb(source_path);
CREATE TABLE IF NOT EXISTS chat_sessions (
    id BIGSERIAL PRIMARY KEY,
    created_at TIMESTAMPTZ DEFAULT now(),
    patient_name TEXT,
    mvi_score INT DEFAULT 0,
    red_flags JSONB DEFAULT '{}'::jsonb
);
CREATE TABLE IF NOT EXISTS chat_messages (
    id BIGSERIAL PRIMARY KEY,
    session_id BIGINT REFERENCES chat_sessions(id) ON DELETE CASCADE,
    ts TIMESTAMPTZ DEFAULT now(),
    role TEXT,
    content TEXT
);
DO $$ BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='clinical_kb' AND column_name='page_no') THEN
        ALTER TABLE clinical_kb ADD COLUMN page_no INT;
    END IF;
END $$;
DO $$ BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='clinical_kb' AND column_name='meta') THEN
        ALTER TABLE clinical_kb ADD COLUMN meta JSONB DEFAULT '{}'::jsonb;
    END IF;
END $$;
