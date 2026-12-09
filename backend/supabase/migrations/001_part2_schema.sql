-- THE LOST & FOUND DETECTIVE - PART 2 DATABASE MIGRATION
-- Target: Supabase PostgreSQL + Supabase Storage

-- Enable UUID generation helper
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- 1. USERS TABLE
CREATE TABLE IF NOT EXISTS public.users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    full_name TEXT NOT NULL CHECK (char_length(trim(full_name)) >= 2),
    email TEXT NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now())
);

-- 2. ITEMS TABLE
CREATE TABLE IF NOT EXISTS public.items (
    id TEXT PRIMARY KEY,
    user_id UUID REFERENCES public.users(id) ON DELETE SET NULL,
    item_name TEXT NOT NULL CHECK (char_length(trim(item_name)) >= 2),
    category TEXT NOT NULL CHECK (
        category IN (
            'electronics',
            'documents',
            'accessories',
            'bags',
            'keys',
            'clothing',
            'jewelry',
            'other'
        )
    ),
    description TEXT NOT NULL CHECK (char_length(trim(description)) >= 5),
    item_type TEXT NOT NULL CHECK (item_type IN ('lost', 'found')),
    image_url TEXT,
    image_filename TEXT,
    location TEXT NOT NULL CHECK (char_length(trim(location)) >= 2),
    latitude DOUBLE PRECISION CHECK (latitude IS NULL OR (latitude >= -90 AND latitude <= 90)),
    longitude DOUBLE PRECISION CHECK (longitude IS NULL OR (longitude >= -180 AND longitude <= 180)),
    item_date DATE NOT NULL,
    item_time TEXT NOT NULL,
    additional_details JSONB NOT NULL DEFAULT '{}'::jsonb,
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'matched', 'recovered')),
    image_embedding DOUBLE PRECISION[],
    text_embedding DOUBLE PRECISION[],
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now())
);

-- 3. MATCHES TABLE
CREATE TABLE IF NOT EXISTS public.matches (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lost_item_id TEXT NOT NULL REFERENCES public.items(id) ON DELETE CASCADE,
    found_item_id TEXT NOT NULL REFERENCES public.items(id) ON DELETE CASCADE,
    image_similarity DOUBLE PRECISION NOT NULL CHECK (image_similarity >= 0 AND image_similarity <= 100),
    text_similarity DOUBLE PRECISION NOT NULL CHECK (text_similarity >= 0 AND text_similarity <= 100),
    location_similarity DOUBLE PRECISION NOT NULL CHECK (location_similarity >= 0 AND location_similarity <= 100),
    time_similarity DOUBLE PRECISION NOT NULL CHECK (time_similarity >= 0 AND time_similarity <= 100),
    overall_score DOUBLE PRECISION NOT NULL CHECK (overall_score >= 0 AND overall_score <= 100),
    match_category TEXT NOT NULL CHECK (
        match_category IN ('High Potential Match', 'Possible Match', 'Low Similarity')
    ),
    explanation TEXT NOT NULL,
    match_status TEXT NOT NULL DEFAULT 'pending_review' CHECK (
        match_status IN ('pending_review', 'dismissed', 'verified_part_3')
    ),
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now()),
    CONSTRAINT uq_matches_lost_found_pair UNIQUE (lost_item_id, found_item_id),
    CONSTRAINT chk_distinct_items CHECK (lost_item_id <> found_item_id)
);

-- 4. NOTIFICATIONS TABLE
CREATE TABLE IF NOT EXISTS public.notifications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES public.users(id) ON DELETE CASCADE,
    item_id TEXT REFERENCES public.items(id) ON DELETE CASCADE,
    match_id UUID REFERENCES public.matches(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    notification_type TEXT NOT NULL DEFAULT 'potential_match',
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now())
);

-- PERFORMANCE INDEXES
CREATE INDEX IF NOT EXISTS idx_items_type_status ON public.items (item_type, status);
CREATE INDEX IF NOT EXISTS idx_items_category ON public.items (category);
CREATE INDEX IF NOT EXISTS idx_items_user_id ON public.items (user_id);
CREATE INDEX IF NOT EXISTS idx_items_created_at ON public.items (created_at DESC);

CREATE INDEX IF NOT EXISTS idx_matches_lost_item ON public.matches (lost_item_id, overall_score DESC);
CREATE INDEX IF NOT EXISTS idx_matches_found_item ON public.matches (found_item_id);
CREATE INDEX IF NOT EXISTS idx_matches_overall_score ON public.matches (overall_score DESC);
CREATE INDEX IF NOT EXISTS idx_matches_category ON public.matches (match_category);

CREATE INDEX IF NOT EXISTS idx_notifications_user_read ON public.notifications (user_id, is_read, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_notifications_created_at ON public.notifications (created_at DESC);

-- UPDATED_AT TRIGGER FUNCTION
CREATE OR REPLACE FUNCTION public.set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = timezone('utc', now());
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_items_updated_at ON public.items;
CREATE TRIGGER trg_items_updated_at
BEFORE UPDATE ON public.items
FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

DROP TRIGGER IF EXISTS trg_matches_updated_at ON public.matches;
CREATE TRIGGER trg_matches_updated_at
BEFORE UPDATE ON public.matches
FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- ROW LEVEL SECURITY (RLS)
ALTER TABLE public.users ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.items ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.matches ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.notifications ENABLE ROW LEVEL SECURITY;

-- Users policies: users can view and update only their own profile
DROP POLICY IF EXISTS "Users can view own profile" ON public.users;
CREATE POLICY "Users can view own profile"
    ON public.users FOR SELECT
    TO authenticated
    USING (auth.uid() = id);

DROP POLICY IF EXISTS "Users can update own profile" ON public.users;
CREATE POLICY "Users can update own profile"
    ON public.users FOR UPDATE
    TO authenticated
    USING (auth.uid() = id)
    WITH CHECK (auth.uid() = id);

-- Items policies: public catalog read (backend strips private details), owners manage their own items
DROP POLICY IF EXISTS "Items are viewable by authenticated and anon clients" ON public.items;
CREATE POLICY "Items are viewable by authenticated and anon clients"
    ON public.items FOR SELECT
    TO anon, authenticated
    USING (true);

DROP POLICY IF EXISTS "Authenticated users can insert their own items" ON public.items;
CREATE POLICY "Authenticated users can insert their own items"
    ON public.items FOR INSERT
    TO authenticated
    WITH CHECK (auth.uid() = user_id OR user_id IS NULL);

DROP POLICY IF EXISTS "Owners can update their own items" ON public.items;
CREATE POLICY "Owners can update their own items"
    ON public.items FOR UPDATE
    TO authenticated
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

-- Matches policies: readable for matching workflow, managed server-side via service role
DROP POLICY IF EXISTS "Authenticated users can view matches" ON public.matches;
CREATE POLICY "Authenticated users can view matches"
    ON public.matches FOR SELECT
    TO authenticated
    USING (true);

-- Notifications policies: private per user
DROP POLICY IF EXISTS "Users can view own notifications" ON public.notifications;
CREATE POLICY "Users can view own notifications"
    ON public.notifications FOR SELECT
    TO authenticated
    USING (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users can update own notifications" ON public.notifications;
CREATE POLICY "Users can update own notifications"
    ON public.notifications FOR UPDATE
    TO authenticated
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

-- SUPABASE STORAGE BUCKET FOR ITEM IMAGES
INSERT INTO storage.buckets (id, name, public)
VALUES ('item-images', 'item-images', true)
ON CONFLICT (id) DO NOTHING;

DROP POLICY IF EXISTS "Public read access for item images" ON storage.objects;
CREATE POLICY "Public read access for item images"
    ON storage.objects FOR SELECT
    TO public
    USING (bucket_id = 'item-images');

DROP POLICY IF EXISTS "Authenticated uploads to item images" ON storage.objects;
CREATE POLICY "Authenticated uploads to item images"
    ON storage.objects FOR INSERT
    TO authenticated
    WITH CHECK (bucket_id = 'item-images');

