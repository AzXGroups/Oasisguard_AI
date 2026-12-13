-- OasisGuard AI v0.7.1 — Private Durable Feedback Table for Supabase (Free Tier)
-- Run in Supabase SQL Editor. Row-Level Security (RLS) is ENABLED with NO public policies,
-- so anonymous/public clients can NEVER read or write rows; only the server-side
-- OASISGUARD_FEEDBACK_SUPABASE_KEY (service_role key on Render) can insert and export rows.

CREATE TABLE IF NOT EXISTS public.feedback_submissions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    submitted_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    app_version TEXT NOT NULL DEFAULT '0.7.1',
    participant_role TEXT NOT NULL,
    device_type TEXT NOT NULL,
    ease_of_use INTEGER NOT NULL CHECK (ease_of_use BETWEEN 1 AND 5),
    task_completion TEXT NOT NULL,
    clarity_of_results INTEGER NOT NULL CHECK (clarity_of_results BETWEEN 1 AND 5),
    assistant_quality INTEGER CHECK (assistant_quality IS NULL OR assistant_quality BETWEEN 1 AND 5),
    what_was_useful TEXT NOT NULL DEFAULT '',
    no_issues_encountered BOOLEAN NOT NULL DEFAULT FALSE,
    encountered_issues TEXT NOT NULL DEFAULT '',
    improvement_suggestions TEXT NOT NULL DEFAULT '',
    workspace TEXT NOT NULL,
    lang TEXT NOT NULL
);

ALTER TABLE public.feedback_submissions
    ADD COLUMN IF NOT EXISTS what_was_useful TEXT NOT NULL DEFAULT '',
    ADD COLUMN IF NOT EXISTS no_issues_encountered BOOLEAN NOT NULL DEFAULT FALSE;

ALTER TABLE public.feedback_submissions ENABLE ROW LEVEL SECURITY;

-- Intentionally NO anon/authenticated SELECT or INSERT policies:
-- All reads/writes go strictly through the OasisGuard FastAPI backend using the server-side service_role key.
