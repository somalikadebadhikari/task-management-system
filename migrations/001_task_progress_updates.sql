-- Progress updates and proof files for tasks.
-- Run once against an existing database:  psql "$DATABASE_URL" -f migrations/001_task_progress_updates.sql
-- (schema.sql already contains these tables for fresh databases.)

CREATE TABLE IF NOT EXISTS task_updates (
    id               UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    task_id          UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    author_id        UUID NOT NULL REFERENCES users(id),
    note             TEXT NOT NULL DEFAULT '',
    progress_percent SMALLINT CHECK (progress_percent BETWEEN 0 AND 100),
    link             VARCHAR(500),
    created_at       TIMESTAMP NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_task_updates_task ON task_updates(task_id);

CREATE TABLE IF NOT EXISTS task_proof_files (
    id           UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    update_id    UUID NOT NULL REFERENCES task_updates(id) ON DELETE CASCADE,
    task_id      UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    filename     VARCHAR(255) NOT NULL,
    content_type VARCHAR(100) NOT NULL,
    size_bytes   INTEGER NOT NULL,
    data         BYTEA NOT NULL,
    uploaded_at  TIMESTAMP NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_task_proof_files_update ON task_proof_files(update_id);
CREATE INDEX IF NOT EXISTS idx_task_proof_files_task ON task_proof_files(task_id);
