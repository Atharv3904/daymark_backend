CREATE INDEX IF NOT EXISTS tasks_productivity_agg_idx
    ON tasks (user_id, due_date, status)
    WHERE deleted_at IS NULL
      AND due_date IS NOT NULL
      AND status <> 'cancelled';

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'profiles_timezone_non_empty_check'
          AND conrelid = 'profiles'::regclass
    ) THEN
        ALTER TABLE profiles
            ADD CONSTRAINT profiles_timezone_non_empty_check
            CHECK (LENGTH(TRIM(timezone)) > 0);
    END IF;
END $$;
