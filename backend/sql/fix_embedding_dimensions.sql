-- ======================================================================
-- Fix Embedding Dimensions for OpenAI text-embedding-3-small
-- Run this in Supabase SQL Editor
-- ======================================================================

-- Drop the existing index (references the old vector column)
DROP INDEX IF EXISTS idx_clinical_kb_embedding;

-- Alter the column to use 1536 dimensions (OpenAI text-embedding-3-small)
ALTER TABLE clinical_kb 
ALTER COLUMN embedding TYPE VECTOR(1536);

-- Recreate the index with the new dimensions
CREATE INDEX idx_clinical_kb_embedding
    ON clinical_kb USING ivfflat (embedding vector_cosine_ops)
    WITH (lists = 100);

-- Verify the change
SELECT column_name, data_type, udt_name 
FROM information_schema.columns 
WHERE table_name = 'clinical_kb' AND column_name = 'embedding';

