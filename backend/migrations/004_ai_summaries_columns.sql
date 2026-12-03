-- Module 4: extra columns on ai_summaries. Safe to run more than once.
-- Run from the backend folder:  psql -U postgres -d task_tracker -f migrations/004_ai_summaries_columns.sql
ALTER TABLE ai_summaries ADD COLUMN IF NOT EXISTS source     VARCHAR(20) NOT NULL DEFAULT 'template';  -- 'llm' or 'template'
ALTER TABLE ai_summaries ADD COLUMN IF NOT EXISTS model_name VARCHAR(60);
ALTER TABLE ai_summaries ADD COLUMN IF NOT EXISTS period_days INT NOT NULL DEFAULT 30;
ALTER TABLE ai_summaries ADD COLUMN IF NOT EXISTS facts      JSONB;           -- the exact facts the text was written from
ALTER TABLE ai_summaries ADD COLUMN IF NOT EXISTS check_note VARCHAR(255);    -- why the AI text was rejected, if it was
CREATE INDEX IF NOT EXISTS idx_ai_summaries_lookup ON ai_summaries(user_id, scope_type, period_days, generated_at DESC);
