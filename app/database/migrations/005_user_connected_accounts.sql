-- =============================================================================
-- Migration: 005_user_connected_accounts.sql
-- Description: Connected Apps integration schema and single-use OAuth states
-- Target Tables: public.user_connected_accounts, public.oauth_states
-- Security Notes:
--   1. Accessible exclusively to service_role / postgres backend connections.
--   2. Explicitly REVOKED from anon and authenticated browser PostgREST roles.
--   3. All access tokens stored in user_connected_accounts MUST be encrypted at rest.
-- =============================================================================

BEGIN;

-- ---------------------------------------------------------------------------
-- 1. Create user_connected_accounts table
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.user_connected_accounts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    provider TEXT NOT NULL,
    account_id TEXT NOT NULL,
    account_username TEXT NOT NULL,
    account_display_name TEXT,
    avatar_url TEXT,
    profile_url TEXT,
    public_repos_count INT DEFAULT 0,
    encrypted_access_token TEXT NOT NULL,
    token_type TEXT DEFAULT 'bearer',
    scope TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now()),
    CONSTRAINT uq_user_connected_provider UNIQUE (user_id, provider)
);

-- Fast lookup index for user + provider
CREATE INDEX IF NOT EXISTS idx_user_connected_accounts_lookup
    ON public.user_connected_accounts(user_id, provider);

-- ---------------------------------------------------------------------------
-- 2. Trigger for updated_at on user_connected_accounts
-- ---------------------------------------------------------------------------
DROP TRIGGER IF EXISTS set_user_connected_accounts_updated_at ON public.user_connected_accounts;
CREATE TRIGGER set_user_connected_accounts_updated_at
    BEFORE UPDATE ON public.user_connected_accounts
    FOR EACH ROW
    EXECUTE FUNCTION public.handle_user_connected_accounts_updated_at();

-- ---------------------------------------------------------------------------
-- 3. Create oauth_states table (Single-use server-side OAuth states)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.oauth_states (
    state TEXT PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    browser_binding_hash TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now()),
    expires_at TIMESTAMPTZ NOT NULL
);

-- Index for atomic query: DELETE ... WHERE state = %s AND expires_at > now()
CREATE INDEX IF NOT EXISTS idx_oauth_states_lookup
    ON public.oauth_states(state, user_id, expires_at);

-- ---------------------------------------------------------------------------
-- 4. Enable Row Level Security (RLS)
-- ---------------------------------------------------------------------------
ALTER TABLE public.user_connected_accounts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.oauth_states ENABLE ROW LEVEL SECURITY;

-- ---------------------------------------------------------------------------
-- 5. Lock down access from client-side browser roles (PostgREST)
-- ---------------------------------------------------------------------------
-- Direct browser access must be completely blocked to prevent client-side
-- tampering, creation, or querying of encrypted tokens or OAuth states.
REVOKE ALL ON TABLE public.user_connected_accounts FROM anon, authenticated;
REVOKE ALL ON TABLE public.oauth_states FROM anon, authenticated;

-- Grant access strictly to the backend application (service_role / postgres)
GRANT ALL ON TABLE public.user_connected_accounts TO service_role;
GRANT ALL ON TABLE public.user_connected_accounts TO postgres;

GRANT ALL ON TABLE public.oauth_states TO service_role;
GRANT ALL ON TABLE public.oauth_states TO postgres;

COMMIT;

-- ---------------------------------------------------------------------------
-- 6. Verification query (returns the 2 created tables)
-- ---------------------------------------------------------------------------
SELECT
    table_schema,
    table_name,
    table_type
FROM information_schema.tables
WHERE table_schema = 'public'
  AND table_name IN ('user_connected_accounts', 'oauth_states')
ORDER BY table_name;
