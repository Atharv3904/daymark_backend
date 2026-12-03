CREATE TABLE IF NOT EXISTS categories (
    id UUID PRIMARY KEY,
    user_id UUID NULL REFERENCES users(id) ON DELETE CASCADE,
    name VARCHAR(60) NOT NULL,
    is_built_in BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT categories_built_in_user_check CHECK (
        (is_built_in = TRUE AND user_id IS NULL)
        OR (is_built_in = FALSE AND user_id IS NOT NULL)
    )
);

CREATE UNIQUE INDEX IF NOT EXISTS categories_unique_scope_name_idx
    ON categories (
        COALESCE(user_id, '00000000-0000-0000-0000-000000000000'::uuid),
        LOWER(TRIM(name))
    );

INSERT INTO categories (id, user_id, name, is_built_in)
VALUES
    ('11111111-1111-4111-8111-111111111101', NULL, 'Work', TRUE),
    ('11111111-1111-4111-8111-111111111102', NULL, 'Study', TRUE),
    ('11111111-1111-4111-8111-111111111103', NULL, 'Personal', TRUE),
    ('11111111-1111-4111-8111-111111111104', NULL, 'Health', TRUE),
    ('11111111-1111-4111-8111-111111111105', NULL, 'Fitness', TRUE),
    ('11111111-1111-4111-8111-111111111106', NULL, 'Shopping', TRUE),
    ('11111111-1111-4111-8111-111111111107', NULL, 'Finance', TRUE),
    ('11111111-1111-4111-8111-111111111108', NULL, 'Other', TRUE)
ON CONFLICT DO NOTHING;

CREATE TABLE IF NOT EXISTS tasks (
    id UUID PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    category_id UUID NULL REFERENCES categories(id) ON DELETE SET NULL,
    title VARCHAR(200) NOT NULL,
    description TEXT NULL,
    start_date DATE NULL,
    due_date DATE NULL,
    start_time TIME NULL,
    end_time TIME NULL,
    priority VARCHAR(16) NOT NULL DEFAULT 'medium',
    status VARCHAR(16) NOT NULL DEFAULT 'pending',
    completed_at TIMESTAMPTZ NULL,
    deleted_at TIMESTAMPTZ NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT tasks_priority_check CHECK (
        priority IN ('low', 'medium', 'high', 'urgent')
    ),
    CONSTRAINT tasks_status_check CHECK (
        status IN ('pending', 'in_progress', 'completed', 'cancelled')
    ),
    CONSTRAINT tasks_date_order_check CHECK (
        due_date IS NULL OR start_date IS NULL OR due_date >= start_date
    ),
    CONSTRAINT tasks_time_order_check CHECK (
        start_time IS NULL
        OR end_time IS NULL
        OR start_date IS DISTINCT FROM due_date
        OR end_time > start_time
    )
);

CREATE INDEX IF NOT EXISTS tasks_active_user_due_date_idx
    ON tasks (user_id, due_date)
    WHERE deleted_at IS NULL;

CREATE INDEX IF NOT EXISTS tasks_active_user_status_due_date_idx
    ON tasks (user_id, status, due_date)
    WHERE deleted_at IS NULL;
