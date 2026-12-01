"""
CricketGPT — GitHub Connected Account Storage Service

Handles database interactions for user connected accounts with strict ownership
enforcement and zero exposure of plaintext credentials.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional
from uuid import UUID

from app.core.crypto import decrypt_credential, encrypt_credential
from app.database.connection import get_db_connection

logger = logging.getLogger(__name__)

PROVIDER_GITHUB = "github"


def save_connected_account(
    user_id: UUID,
    profile_data: Dict[str, Any],
    raw_access_token: str,
    scope: str,
) -> Dict[str, Any]:
    """
    Encrypt and persist a user's connected GitHub account credentials.
    Strictly binds record to the authenticated user_id.

    Returns the sanitized public profile record (omits encrypted credentials).
    """
    # 1. Encrypt token before writing to PostgreSQL
    encrypted_token = encrypt_credential(raw_access_token)

    account_id = str(profile_data.get("id") or "")
    username = str(profile_data.get("login") or "").strip()
    display_name = profile_data.get("name")
    avatar_url = profile_data.get("avatar_url")
    profile_url = profile_data.get("html_url") or f"https://github.com/{username}"
    public_repos = int(profile_data.get("public_repos") or 0)

    query = """
        INSERT INTO public.user_connected_accounts (
            user_id,
            provider,
            account_id,
            account_username,
            account_display_name,
            avatar_url,
            profile_url,
            public_repos_count,
            encrypted_access_token,
            token_type,
            scope
        ) VALUES (
            %s, %s, %s, %s, %s,
            %s, %s, %s, %s, 'bearer', %s
        )
        ON CONFLICT (user_id, provider) DO UPDATE SET
            account_id = EXCLUDED.account_id,
            account_username = EXCLUDED.account_username,
            account_display_name = EXCLUDED.account_display_name,
            avatar_url = EXCLUDED.avatar_url,
            profile_url = EXCLUDED.profile_url,
            public_repos_count = EXCLUDED.public_repos_count,
            encrypted_access_token = EXCLUDED.encrypted_access_token,
            token_type = EXCLUDED.token_type,
            scope = EXCLUDED.scope,
            updated_at = timezone('utc'::text, now())
        RETURNING id, user_id, provider, account_id, account_username, account_display_name,
                  avatar_url, profile_url, public_repos_count, scope, created_at, updated_at;
    """

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                query,
                (
                    user_id,
                    PROVIDER_GITHUB,
                    account_id,
                    username,
                    display_name,
                    avatar_url,
                    profile_url,
                    public_repos,
                    encrypted_token,
                    scope,
                ),
            )
            row = cur.fetchone()
            conn.commit()
            if not row:
                raise RuntimeError("Failed to persist connected GitHub account.")
            columns = [col.name for col in cur.description]
            return dict(zip(columns, row))


def get_connection_status(user_id: UUID) -> Dict[str, Any]:
    """
    Retrieve connection status and public profile information for the authenticated user.
    Never exposes the encrypted or decrypted access token.
    """
    query = """
        SELECT id, user_id, provider, account_id, account_username, account_display_name,
               avatar_url, profile_url, public_repos_count, scope, created_at, updated_at
        FROM public.user_connected_accounts
        WHERE user_id = %s AND provider = %s;
    """
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (user_id, PROVIDER_GITHUB))
            row = cur.fetchone()
            if not row:
                return {"connected": False, "provider": PROVIDER_GITHUB}
            columns = [col.name for col in cur.description]
            data = dict(zip(columns, row))
            data["connected"] = True
            return data


def get_decrypted_access_token(user_id: UUID) -> Optional[str]:
    """
    Internal service helper to retrieve and decrypt the user's GitHub access token.
    Must never be called from or exposed to user-facing API responses.
    """
    query = """
        SELECT encrypted_access_token
        FROM public.user_connected_accounts
        WHERE user_id = %s AND provider = %s;
    """
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (user_id, PROVIDER_GITHUB))
            row = cur.fetchone()
            if not row or not row[0]:
                return None
            encrypted_envelope = row[0]

    return decrypt_credential(encrypted_envelope)


def delete_connected_account(user_id: UUID) -> bool:
    """
    Delete the user's connected account record locally.
    Enforces strict user_id filtering.
    """
    query = """
        DELETE FROM public.user_connected_accounts
        WHERE user_id = %s AND provider = %s
        RETURNING id;
    """
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (user_id, PROVIDER_GITHUB))
            row = cur.fetchone()
            conn.commit()
            deleted = bool(row)
            if deleted:
                logger.info("Deleted connected GitHub account record for user %s.", user_id)
            return deleted
