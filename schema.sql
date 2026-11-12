-- ============================================================
-- AI-Based Task Tracking and Accountability System
-- Database Schema (PostgreSQL)
-- ============================================================

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ------------------------------------------------------------
-- 1. DEPARTMENTS
-- ------------------------------------------------------------
CREATE TABLE departments (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name        VARCHAR(100) NOT NULL UNIQUE,
    created_at  TIMESTAMP NOT NULL DEFAULT now()
);

-- ------------------------------------------------------------
-- 2. USERS
-- Models the institutional hierarchy via self-referencing FK
-- (reports_to). role determines dashboard rendering & permissions.
-- ------------------------------------------------------------
CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name            VARCHAR(150) NOT NULL,
    email           VARCHAR(150) NOT NULL UNIQUE,
    password_hash   VARCHAR(255) NOT NULL,
    role            VARCHAR(20) NOT NULL CHECK (role IN
                        ('SUPERADMIN','DIRECTOR','PRINCIPAL','HOD','STAFF')),
    department_id   UUID REFERENCES departments(id),
    reports_to      UUID REFERENCES users(id),      -- hierarchy chain
    date_joined     DATE NOT NULL DEFAULT CURRENT_DATE,
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    last_login_at   TIMESTAMP,
    created_at      TIMESTAMP NOT NULL DEFAULT now()
);

CREATE INDEX idx_users_department ON users(department_id);
CREATE INDEX idx_users_reports_to ON users(reports_to);

-- ------------------------------------------------------------
-- 3. TASKS
-- Central entity. assigner_id = who created/delegated it,
-- assignee_id = who it's assigned to.
-- ------------------------------------------------------------
CREATE TABLE tasks (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    title           VARCHAR(200) NOT NULL,
    description     TEXT,
    category        VARCHAR(20) CHECK (category IN
                        ('TEACHING','ADMIN','RESEARCH','GRADING','COMPLIANCE','OTHER')),
    priority        VARCHAR(10) NOT NULL CHECK (priority IN ('LOW','MEDIUM','HIGH')),
    estimated_hours NUMERIC(5,2),
    deadline        TIMESTAMP NOT NULL,
    created_at      TIMESTAMP NOT NULL DEFAULT now(),
    assigned_at     TIMESTAMP NOT NULL DEFAULT now(),
    completed_at    TIMESTAMP,
    assigner_id     UUID NOT NULL REFERENCES users(id),
    assignee_id     UUID NOT NULL REFERENCES users(id),
    department_id   UUID REFERENCES departments(id),
    status          VARCHAR(20) NOT NULL DEFAULT 'ASSIGNED' CHECK (status IN
                        ('ASSIGNED','IN_PROGRESS','SUBMITTED','VERIFIED','CLOSED'))
);

CREATE INDEX idx_tasks_assignee ON tasks(assignee_id);
CREATE INDEX idx_tasks_assigner ON tasks(assigner_id);
CREATE INDEX idx_tasks_department ON tasks(department_id);
CREATE INDEX idx_tasks_status ON tasks(status);
CREATE INDEX idx_tasks_deadline ON tasks(deadline);

-- ------------------------------------------------------------
-- 4. TASK_STATUS_LOG
-- Every lifecycle transition, timestamped, for the audit trail.
-- ------------------------------------------------------------
CREATE TABLE task_status_log (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    task_id     UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    old_status  VARCHAR(20),
    new_status  VARCHAR(20) NOT NULL,
    changed_by  UUID NOT NULL REFERENCES users(id),
    changed_at  TIMESTAMP NOT NULL DEFAULT now()
);

CREATE INDEX idx_status_log_task ON task_status_log(task_id);

-- ------------------------------------------------------------
-- 4b. TASK_UPDATES / TASK_ATTACHMENTS
-- Progress notes posted by the assignee, with optional proof
-- files (stored in the database so they survive redeploys).
-- ------------------------------------------------------------
CREATE TABLE task_updates (
    id               UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    task_id          UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    author_id        UUID NOT NULL REFERENCES users(id),
    note             TEXT NOT NULL DEFAULT '',
    progress_percent SMALLINT CHECK (progress_percent BETWEEN 0 AND 100),
    link             VARCHAR(500),
    created_at       TIMESTAMP NOT NULL DEFAULT now()
);
CREATE INDEX idx_task_updates_task ON task_updates(task_id);

CREATE TABLE task_proof_files (
    id           UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    update_id    UUID NOT NULL REFERENCES task_updates(id) ON DELETE CASCADE,
    task_id      UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    filename     VARCHAR(255) NOT NULL,
    content_type VARCHAR(100) NOT NULL,
    size_bytes   INTEGER NOT NULL,
    data         BYTEA NOT NULL,
    uploaded_at  TIMESTAMP NOT NULL DEFAULT now()
);
CREATE INDEX idx_task_proof_files_update ON task_proof_files(update_id);
CREATE INDEX idx_task_proof_files_task ON task_proof_files(task_id);

-- ------------------------------------------------------------
-- 5. TASK_REASSIGNMENT
-- Tracks handoffs between staff (feeds anomaly detection --
-- e.g. last-minute reassignment patterns).
-- ------------------------------------------------------------
CREATE TABLE task_reassignment (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    task_id         UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    from_user_id    UUID NOT NULL REFERENCES users(id),
    to_user_id      UUID NOT NULL REFERENCES users(id),
    reassigned_by   UUID NOT NULL REFERENCES users(id),
    reason          VARCHAR(255),
    reassigned_at   TIMESTAMP NOT NULL DEFAULT now()
);

-- ------------------------------------------------------------
-- 6. ESCALATIONS
-- Fired by the accountability engine when a task breaches its
-- deadline threshold without a status update.
-- ------------------------------------------------------------
CREATE TABLE escalations (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    task_id         UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    escalated_to    UUID NOT NULL REFERENCES users(id),
    delay_days      INT NOT NULL,
    escalated_at    TIMESTAMP NOT NULL DEFAULT now(),
    resolved_at     TIMESTAMP,
    resolution_note TEXT
);

CREATE INDEX idx_escalations_task ON escalations(task_id);
CREATE INDEX idx_escalations_user ON escalations(escalated_to);

-- ------------------------------------------------------------
-- 7. TASK_COMMENTS_ATTACHMENTS
-- Engagement signal + proof-of-completion evidence.
-- ------------------------------------------------------------
CREATE TABLE task_attachments (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    task_id         UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    user_id         UUID NOT NULL REFERENCES users(id),
    comment         TEXT,
    file_url        VARCHAR(500),
    created_at      TIMESTAMP NOT NULL DEFAULT now()
);

-- ------------------------------------------------------------
-- 8. PRODUCTIVITY_METRICS
-- Pre-aggregated per-user, per-period metrics -- computed by a
-- scheduled job, consumed by dashboards and the LLM prompt layer.
-- ------------------------------------------------------------
CREATE TABLE productivity_metrics (
    id                      UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id                 UUID NOT NULL REFERENCES users(id),
    period_start            DATE NOT NULL,
    period_end              DATE NOT NULL,
    completion_rate         NUMERIC(5,2),
    on_time_rate            NUMERIC(5,2),
    average_delay_hours     NUMERIC(8,2),
    workload                INT,
    escalation_frequency    INT,
    productivity_score      NUMERIC(6,2),
    computed_at             TIMESTAMP NOT NULL DEFAULT now(),
    UNIQUE(user_id, period_start, period_end)
);

CREATE INDEX idx_metrics_user_period ON productivity_metrics(user_id, period_start);

-- ------------------------------------------------------------
-- 9. ML_PREDICTIONS
-- Stores late-task risk score output per task, from the
-- classification model (Module 4).
-- ------------------------------------------------------------
CREATE TABLE ml_predictions (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    task_id         UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    risk_score      NUMERIC(5,4) NOT NULL,     -- probability 0.0000-1.0000
    model_version   VARCHAR(50) NOT NULL,
    predicted_at    TIMESTAMP NOT NULL DEFAULT now()
);

CREATE INDEX idx_predictions_task ON ml_predictions(task_id);

-- ------------------------------------------------------------
-- 10. AI_SUMMARIES
-- Cached LLM-generated natural language summaries per role/scope.
-- ------------------------------------------------------------
CREATE TABLE ai_summaries (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL REFERENCES users(id),   -- who the summary is FOR
    scope_type      VARCHAR(20) NOT NULL CHECK (scope_type IN
                        ('INSTITUTION','DEPARTMENT','PERSONAL')),
    department_id   UUID REFERENCES departments(id),
    period_start    DATE NOT NULL,
    period_end      DATE NOT NULL,
    summary_text    TEXT NOT NULL,
    generated_at    TIMESTAMP NOT NULL DEFAULT now()
);

-- ------------------------------------------------------------
-- 11. CALENDAR_SYNC
-- Maps a task to its Google Calendar event for a given user.
-- ------------------------------------------------------------
CREATE TABLE calendar_sync (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    task_id         UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    user_id         UUID NOT NULL REFERENCES users(id),
    google_event_id VARCHAR(255) NOT NULL,
    synced_at       TIMESTAMP NOT NULL DEFAULT now(),
    UNIQUE(task_id, user_id)
);

-- ------------------------------------------------------------
-- 12. GOOGLE_OAUTH_TOKENS
-- Stores refresh tokens per user for Calendar API access.
-- ------------------------------------------------------------
CREATE TABLE google_oauth_tokens (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL UNIQUE REFERENCES users(id),
    refresh_token   VARCHAR(500) NOT NULL,
    access_token    VARCHAR(500),
    expires_at      TIMESTAMP,
    connected_at    TIMESTAMP NOT NULL DEFAULT now()
);

-- ============================================================
-- End of schema
-- ============================================================
