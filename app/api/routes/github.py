"""
CricketGPT — GitHub Account Connection API Routes

Provides secure endpoints for the Connected Apps GitHub integration:
- GET  /api/integrations/github/authorize  — Initiates OAuth with one-time server-side state.
- GET  /api/integrations/github/callback   — Validates state, exchanges code, encrypts token, redirects to UI.
- GET  /api/integrations/github/status     — Returns connected account status (never exposes token).
- POST /api/integrations/github/disconnect — Revokes remote grant and removes credentials locally.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional
from urllib.parse import quote

from fastapi import APIRouter, Cookie, Depends, HTTPException, Query, Request, Response, status
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

from app.core.security import AuthenticatedUser, get_current_user
from app.services.github.connection_service import (
    delete_connected_account,
    get_connection_status,
    get_decrypted_access_token,
    save_connected_account,
)
from app.services.github.oauth_service import (
    DEFAULT_GITHUB_SCOPES,
    GitHubOAuthError,
    consume_oauth_state,
    create_oauth_authorization_url,
    exchange_code_for_token,
    fetch_github_user_profile,
    get_github_oauth_config,
    revoke_github_token,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/integrations/github", tags=["GitHub Integration"])

COOKIE_BROWSER_NONCE = "cricket_gh_nonce"


# ---------------------------------------------------------------------------
# Pydantic Schemas
# ---------------------------------------------------------------------------

class GitHubAuthorizeResponse(BaseModel):
    """Response returned when initiating GitHub OAuth."""
    authorization_url: str = Field(..., description="GitHub OAuth authorization URL")
    state: str = Field(..., description="One-time server-side state parameter")


class GitHubConnectionStatusResponse(BaseModel):
    """Sanitized public status of connected GitHub account."""
    connected: bool = Field(..., description="Whether GitHub account is connected")
    provider: str = Field(default="github", description="Provider identifier")
    account_username: Optional[str] = Field(default=None, description="GitHub username")
    account_display_name: Optional[str] = Field(default=None, description="GitHub display name")
    avatar_url: Optional[str] = Field(default=None, description="GitHub avatar URL")
    profile_url: Optional[str] = Field(default=None, description="GitHub profile URL")
    public_repos_count: Optional[int] = Field(default=0, description="Public repositories count")
    scope: Optional[str] = Field(default=None, description="Granted OAuth scopes")
    created_at: Optional[Any] = Field(default=None, description="Connection timestamp")
    updated_at: Optional[Any] = Field(default=None, description="Last update timestamp")


class GitHubDisconnectResponse(BaseModel):
    """Response returned after disconnecting GitHub account."""
    status: str = Field(default="disconnected", description="Connection status")
    success: bool = Field(default=True, description="Whether disconnection completed successfully")


# ---------------------------------------------------------------------------
# API Endpoints
# ---------------------------------------------------------------------------

@router.get(
    "/authorize",
    response_model=GitHubAuthorizeResponse,
    summary="Initiate GitHub OAuth connection",
)
def authorize_github(
    response: Response,
    current_user: AuthenticatedUser = Depends(get_current_user),
):
    """
    Start the GitHub account connection flow for the authenticated user.
    Generates a cryptographically random, one-time state saved in the database
    with a 5-minute TTL, sets an HTTP-only browser-binding cookie, and returns
    the authorization URL requesting read-only scopes (read:user, public_repo).
    """
    try:
        auth_url, state, browser_nonce = create_oauth_authorization_url(
            user_id=current_user.id,
            scopes=DEFAULT_GITHUB_SCOPES,
        )
    except GitHubOAuthError as err:
        logger.error("Failed to generate GitHub authorization URL: %s", err)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(err),
        )

    # Set secure browser-binding nonce cookie
    response.set_cookie(
        key=COOKIE_BROWSER_NONCE,
        value=browser_nonce,
        max_age=300,
        httponly=True,
        samesite="lax",
        secure=False,  # Allowed for local development; in production HTTPS handles secure flag
    )

    return GitHubAuthorizeResponse(authorization_url=auth_url, state=state)


@router.get(
    "/callback",
    summary="GitHub OAuth callback",
    response_class=RedirectResponse,
)
def github_oauth_callback(
    request: Request,
    response: Response,
    code: Optional[str] = Query(default=None),
    state: Optional[str] = Query(default=None),
    error: Optional[str] = Query(default=None),
    error_description: Optional[str] = Query(default=None),
    cricket_gh_nonce: Optional[str] = Cookie(default=None),
):
    """
    Handle the OAuth redirect callback from GitHub.
    This is a browser navigation endpoint (no Bearer token is attached by GitHub).
    The user's identity is strictly resolved from the single-use state record
    consumed from the database.
    """
    cfg = get_github_oauth_config()
    frontend_account_url = f"{cfg['frontend_url']}/account"

    # Helper to construct redirect URLs with status query parameters
    def build_redirect(status_param: str, code_param: Optional[str] = None) -> RedirectResponse:
        url = f"{frontend_account_url}?connected=github&status={status_param}"
        if code_param:
            url += f"&error_code={quote(code_param)}"
        redirect_resp = RedirectResponse(url=url, status_code=status.HTTP_302_FOUND)
        redirect_resp.delete_cookie(COOKIE_BROWSER_NONCE)
        return redirect_resp

    # 1. Handle user cancellation or GitHub errors
    if error:
        logger.info("GitHub authorization cancelled or rejected by user: %s", error)
        return build_redirect("cancelled", error)

    # 2. Check required parameters
    if not code or not state:
        logger.warning("GitHub callback received missing code or state parameters.")
        return build_redirect("error", "missing_parameters")

    # 3. Atomically consume the one-time state record from database
    user_id = consume_oauth_state(state=state, browser_nonce=cricket_gh_nonce)
    if not user_id:
        logger.warning("GitHub OAuth callback rejected: state is invalid, expired, or already consumed.")
        return build_redirect("error", "invalid_state")

    # 4. Exchange code for access token
    try:
        token_data = exchange_code_for_token(code=code)
    except GitHubOAuthError as err:
        logger.error("Token exchange failed for user %s: %s", user_id, err)
        return build_redirect("error", "token_exchange_failed")

    access_token = token_data.get("access_token", "")
    granted_scope = token_data.get("scope") or DEFAULT_GITHUB_SCOPES

    # 5. Fetch GitHub profile
    try:
        profile = fetch_github_user_profile(access_token)
    except GitHubOAuthError as err:
        logger.error("Profile retrieval failed for user %s: %s", user_id, err)
        return build_redirect("error", "profile_retrieval_failed")

    # 6. Encrypt token and persist connected account
    try:
        save_connected_account(
            user_id=user_id,
            profile_data=profile,
            raw_access_token=access_token,
            scope=granted_scope,
        )
    except Exception as exc:
        logger.error("Failed to store connected account for user %s: %s", user_id, exc)
        return build_redirect("error", "storage_failed")

    logger.info("GitHub account successfully connected for user %s (GitHub: %s).", user_id, profile.get("login"))
    return build_redirect("success")


@router.get(
    "/status",
    response_model=GitHubConnectionStatusResponse,
    summary="Get GitHub connection status",
)
def get_status(
    current_user: AuthenticatedUser = Depends(get_current_user),
):
    """
    Get the connected GitHub account details for the authenticated user.
    Never exposes credentials or tokens.
    """
    status_info = get_connection_status(current_user.id)
    return GitHubConnectionStatusResponse(**status_info)


@router.post(
    "/disconnect",
    response_model=GitHubDisconnectResponse,
    summary="Disconnect GitHub account",
)
def disconnect_github(
    current_user: AuthenticatedUser = Depends(get_current_user),
):
    """
    Disconnect the user's GitHub account.
    Attempts remote grant revocation at GitHub, then permanently removes
    the encrypted credentials locally.
    """
    # 1. Fetch decrypted access token if present to attempt remote revocation
    try:
        token = get_decrypted_access_token(current_user.id)
        if token:
            revoke_github_token(token)
    except Exception as exc:
        logger.warning(
            "Remote token revocation encountered an error for user %s (proceeding with local cleanup): %s",
            current_user.id,
            exc,
        )

    # 2. Local deletion is always guaranteed
    delete_connected_account(current_user.id)

    return GitHubDisconnectResponse(status="disconnected", success=True)
