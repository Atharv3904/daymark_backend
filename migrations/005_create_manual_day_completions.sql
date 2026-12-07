CREATE TABLE IF NOT EXISTS manual_day_completions (
    id UUID PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    local_date DATE NOT NULL,
    completed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT manual_day_completions_user_date_unique UNIQUE (user_id, local_date)
);

CREATE INDEX IF NOT EXISTS manual_day_completions_user_date_idx
    ON manual_day_completions (user_id, local_date);
