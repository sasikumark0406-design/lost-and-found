-- THE LOST & FOUND DETECTIVE - PART 3 DATABASE MIGRATION
-- Target: Supabase PostgreSQL (Multi-Agent Verification & Recovery Workflow)

-- 1. Add confidential verification details column on items (server-side only; never exposed publicly)
ALTER TABLE public.items
ADD COLUMN IF NOT EXISTS confidential_details JSONB NOT NULL DEFAULT '{}'::jsonb;

-- 2. Verification & Recovery Sessions Table
CREATE TABLE IF NOT EXISTS public.verification_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    match_id UUID NOT NULL REFERENCES public.matches(id) ON DELETE CASCADE,
    lost_item_id TEXT NOT NULL REFERENCES public.items(id) ON DELETE CASCADE,
    found_item_id TEXT NOT NULL REFERENCES public.items(id) ON DELETE CASCADE,
    claimant_user_id UUID REFERENCES public.users(id) ON DELETE SET NULL,
    finder_user_id UUID REFERENCES public.users(id) ON DELETE SET NULL,
    workflow_stage TEXT NOT NULL DEFAULT 'evidence_collected' CHECK (
        workflow_stage IN (
            'evidence_collected',
            'questions_generated',
            'answers_submitted',
            'verified_recommended',
            'manual_review_required',
            'verification_rejected',
            'recovery_scheduled',
            'recovered'
        )
    ),
    recommendation TEXT NOT NULL DEFAULT 'pending' CHECK (
        recommendation IN (
            'pending',
            'recommended_verified',
            'manual_review',
            'insufficient_match'
        )
    ),
    confidence_score DOUBLE PRECISION NOT NULL DEFAULT 0 CHECK (confidence_score >= 0 AND confidence_score <= 100),
    agent_evidence JSONB NOT NULL DEFAULT '[]'::jsonb,
    questions JSONB NOT NULL DEFAULT '[]'::jsonb,
    answers JSONB NOT NULL DEFAULT '[]'::jsonb,
    evaluation_report JSONB NOT NULL DEFAULT '{}'::jsonb,
    admin_decision TEXT,
    admin_notes TEXT,
    recovery_details JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now()),
    CONSTRAINT uq_verification_session_match UNIQUE (match_id)
);

CREATE INDEX IF NOT EXISTS idx_verification_sessions_match ON public.verification_sessions (match_id);
CREATE INDEX IF NOT EXISTS idx_verification_sessions_stage ON public.verification_sessions (workflow_stage);
CREATE INDEX IF NOT EXISTS idx_verification_sessions_lost_item ON public.verification_sessions (lost_item_id);

DROP TRIGGER IF EXISTS trg_verification_sessions_updated_at ON public.verification_sessions;
CREATE TRIGGER trg_verification_sessions_updated_at
BEFORE UPDATE ON public.verification_sessions
FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 3. Row Level Security for Verification Sessions
ALTER TABLE public.verification_sessions ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Participants can view their verification sessions" ON public.verification_sessions;
CREATE POLICY "Participants can view their verification sessions"
    ON public.verification_sessions FOR SELECT
    TO authenticated
    USING (auth.uid() = claimant_user_id OR auth.uid() = finder_user_id);

