"""
CricketGPT — GitHub OAuth Service

Implements the server-side OAuth flow:
- Generates CSPRNG single-use state values with user binding and 5-minute TTL.
- Atomically consumes state values on callback to prevent CSRF and replay attacks.
- Exchanges authorization codes for access tokens with minimum required read-only scopes.
- Handles remote token revocation with safe failure handling.
"""

from __future__ import annotations

import hashlib
import logging
import os
import secrets
from typing import Any, Dict, Optional, Tuple
from urllib.parse import urlencode
from uuid import UUID

import httpx

from app.database.connection import get_db_connection

logger = logging.getLogger(__name__)

# Minimum required read-only scopes for public repository exploration
DEFAULT_GITHUB_SCOPES = "read:user,public_repo"

GITHUB_OAUTH_AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
GITHUB_OAUTH_TOKEN_URL = "https://github.com/login/oauth/access_token"
GITHUB_USER_API_URL = "https://api.github.com/user"
GITHUB_REVOKE_TOKEN_URL = "https://api.github.com/applications/{client_id}/grant"


class GitHubOAuthError(RuntimeError):
    """Raised when an OAuth communication or configuration error occurs."""
    pass


def get_github_oauth_config() -> Dict[str, str]:
    """Retrieve and validate GitHub OAuth application configuration."""
    client_id = os.getenv("GITHUB_CLIENT_ID", "").strip()
    client_secret = os.getenv("GITHUB_CLIENT_SECRET", "").strip()
    redirect_uri = os.getenv("GITHUB_REDIRECT_URI", "").strip()
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:5173").strip().rstrip("/")

    return {
        "client_id": client_id,
        "client_secret": client_secret,
        "redirect_uri": redirect_uri,
        "frontend_url": frontend_url,
    }


def create_oauth_authorization_url(
    user_id: UUID,
    scopes: str = DEFAULT_GITHUB_SCOPES,
) -> Tuple[str, str, str]:
    """
    Generate a cryptographically secure, one-time OAuth state value,
    store it in the server-side database bound to user_id with a 5-minute TTL,
    and return the GitHub authorization URL, the state, and a browser nonce.

    Returns:
        (authorization_url, state, browser_nonce)
    """
    cfg = get_github_oauth_config()
    client_id = cfg["client_id"]
    if not client_id:
        raise GitHubOAuthError("GITHUB_CLIENT_ID is not configured.")

    # 1. Generate 32 bytes of CSPRNG entropy for state and browser nonce
    state = secrets.token_urlsafe(32)
    browser_nonce = secrets.token_urlsafe(32)
    browser_binding_hash = hashlib.sha256(browser_nonce.encode("utf-8")).hexdigest()

    # 2. Store in database with 5-minute expiration
    query = """
        INSERT INTO public.oauth_states (state, user_id, browser_binding_hash, expires_at)
        VALUES (%s, %s, %s, timezone('utc'::text, now()) + interval '5 minutes');
    """
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (state, user_id, browser_binding_hash))
            conn.commit()

    # 3. Construct GitHub authorization redirect URL
    params: Dict[str, str] = {
        "client_id": client_id,
        "scope": scopes,
        "state": state,
    }
    if cfg["redirect_uri"]:
        params["redirect_uri"] = cfg["redirect_uri"]

    auth_url = f"{GITHUB_OAUTH_AUTHORIZE_URL}?{urlencode(params)}"
    return auth_url, state, browser_nonce


def consume_oauth_state(
    state: str,
    browser_nonce: Optional[str] = None,
) -> Optional[UUID]:
    """
    Atomically validate and delete an OAuth state value from the server-side store.
    If valid, returns the bound user_id (UUID).
    If expired, already consumed, missing, or browser binding fails, returns None.
    """
    if not state or not isinstance(state, str):
        return None

    query = """
        DELETE FROM public.oauth_states
        WHERE state = %s AND expires_at > timezone('utc'::text, now())
        RETURNING user_id, browser_binding_hash;
    """
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (state,))
            row = cur.fetchone()
            conn.commit()
            if not row:
                return None

            user_id = row[0]
            expected_hash = row[1]

            # Optional session/browser binding validation
            if browser_nonce and expected_hash:
                actual_hash = hashlib.sha256(browser_nonce.encode("utf-8")).hexdigest()
                if not secrets.compare_digest(actual_hash, expected_hash):
                    logger.warning("OAuth state browser binding mismatch for state %s.", state[:8])
                    return None

            return UUID(str(user_id))


def exchange_code_for_token(code: str) -> Dict[str, Any]:
    """
    Exchange the temporary GitHub authorization code for an access token.
    Never exposes client_secret in error messages or logs.
    """
    cfg = get_github_oauth_config()
    client_id = cfg["client_id"]
    client_secret = cfg["client_secret"]
    redirect_uri = cfg["redirect_uri"]

    if not client_id or not client_secret:
        raise GitHubOAuthError("GitHub OAuth client credentials are not configured.")

    payload = {
        "client_id": client_id,
        "client_secret": client_secret,
        "code": code,
    }
    if redirect_uri:
        payload["redirect_uri"] = redirect_uri

    headers = {"Accept": "application/json"}

    try:
        with httpx.Client(timeout=15.0) as client:
            resp = client.post(GITHUB_OAUTH_TOKEN_URL, data=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()
    except Exception as exc:
        logger.error("Failed to connect to GitHub OAuth token endpoint: %s", type(exc).__name__)
        raise GitHubOAuthError("Failed to communicate with GitHub token service.") from exc

    if "error" in data:
        err_msg = data.get("error_description") or data.get("error")
        logger.warning("GitHub OAuth token exchange failed: %s", data.get("error"))
        raise GitHubOAuthError(f"GitHub authorization error: {err_msg}")

    access_token = data.get("access_token")
    if not access_token:
        raise GitHubOAuthError("GitHub token response did not contain an access_token.")

    return data


def fetch_github_user_profile(access_token: str) -> Dict[str, Any]:
    """
    Fetch the public user profile from GitHub API using the verified access token.
    """
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Accept": "application/vnd.github+json",
        "User-Agent": "CricketGPT-OAuth",
    }
    try:
        with httpx.Client(timeout=15.0) as client:
            resp = client.get(GITHUB_USER_API_URL, headers=headers)
            resp.raise_for_status()
            return resp.json()
    except Exception as exc:
        logger.error("Failed to fetch user profile from GitHub API: %s", type(exc).__name__)
        raise GitHubOAuthError("Failed to retrieve profile from GitHub.") from exc


def revoke_github_token(access_token: str) -> bool:
    """
    Attempt to revoke the OAuth application grant at GitHub.
    Handles network errors and 404s gracefully without throwing.
    """
    cfg = get_github_oauth_config()
    client_id = cfg["client_id"]
    client_secret = cfg["client_secret"]

    if not client_id or not client_secret or not access_token:
        return False

    url = GITHUB_REVOKE_TOKEN_URL.format(client_id=client_id)
    headers = {"Accept": "application/vnd.github+json"}
    payload = {"access_token": access_token}

    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.request(
                "DELETE",
                url,
                json=payload,
                auth=(client_id, client_secret),
                headers=headers,
            )
            # GitHub returns 204 No Content on successful grant revocation
            if resp.status_code in (200, 204):
                logger.info("Successfully revoked GitHub application authorization.")
                return True
            logger.warning("GitHub token revocation returned status %s.", resp.status_code)
            return False
    except Exception as exc:
        logger.warning("GitHub token revocation request failed: %s", type(exc).__name__)
        return False
