"""
Unit tests for app.services.github.oauth_service & connection_service
"""

import base64
from unittest.mock import MagicMock, patch
from uuid import UUID, uuid4
import pytest

from app.services.github.connection_service import (
    delete_connected_account,
    get_connection_status,
    get_decrypted_access_token,
    save_connected_account,
)
from app.services.github.oauth_service import (
    DEFAULT_GITHUB_SCOPES,
    consume_oauth_state,
    create_oauth_authorization_url,
    exchange_code_for_token,
    fetch_github_user_profile,
    revoke_github_token,
)

TEST_USER_ID = uuid4()
DUMMY_KEY = base64.urlsafe_b64encode(b"01234567890123456789012345678901").decode("ascii")


@pytest.fixture(autouse=True)
def setup_env(monkeypatch):
    monkeypatch.setenv("GITHUB_CLIENT_ID", "test_client_id_123")
    monkeypatch.setenv("GITHUB_CLIENT_SECRET", "test_client_secret_xyz")
    monkeypatch.setenv("GITHUB_REDIRECT_URI", "http://localhost:8000/api/integrations/github/callback")
    monkeypatch.setenv("GITHUB_TOKEN_ENCRYPTION_KEY", DUMMY_KEY)
    monkeypatch.setenv("FRONTEND_URL", "http://localhost:5173")


def test_create_oauth_authorization_url():
    mock_conn = MagicMock()
    mock_cur = MagicMock()
    mock_conn.cursor.return_value.__enter__.return_value = mock_cur

    with patch("app.services.github.oauth_service.get_db_connection") as mock_get_db:
        mock_get_db.return_value.__enter__.return_value = mock_conn

        auth_url, state, nonce = create_oauth_authorization_url(TEST_USER_ID)

        assert "github.com/login/oauth/authorize" in auth_url
        assert "client_id=test_client_id_123" in auth_url
        assert f"state={state}" in auth_url
        assert "scope=read%3Auser%2Cpublic_repo" in auth_url
        assert len(state) >= 32
        assert len(nonce) >= 32

        # Verify DB insert happened
        assert mock_cur.execute.called
        query, params = mock_cur.execute.call_args[0]
        assert "INSERT INTO public.oauth_states" in query
        assert params[0] == state
        assert params[1] == TEST_USER_ID


def test_consume_oauth_state_success():
    mock_conn = MagicMock()
    mock_cur = MagicMock()
    mock_cur.fetchone.return_value = (str(TEST_USER_ID), None)
    mock_conn.cursor.return_value.__enter__.return_value = mock_cur

    with patch("app.services.github.oauth_service.get_db_connection") as mock_get_db:
        mock_get_db.return_value.__enter__.return_value = mock_conn

        user_id = consume_oauth_state("valid_state_123")
        assert user_id == TEST_USER_ID

        # Verify atomic delete query
        assert mock_cur.execute.called
        query, params = mock_cur.execute.call_args[0]
        assert "DELETE FROM public.oauth_states" in query
        assert params[0] == "valid_state_123"


def test_consume_oauth_state_replay_or_expired():
    mock_conn = MagicMock()
    mock_cur = MagicMock()
    # 0 rows returned (already deleted or expired)
    mock_cur.fetchone.return_value = None
    mock_conn.cursor.return_value.__enter__.return_value = mock_cur

    with patch("app.services.github.oauth_service.get_db_connection") as mock_get_db:
        mock_get_db.return_value.__enter__.return_value = mock_conn

        user_id = consume_oauth_state("consumed_or_expired_state")
        assert user_id is None


def test_exchange_code_for_token_success():
    mock_resp = MagicMock()
    mock_resp.json.return_value = {
        "access_token": "gho_mock_access_token_123",
        "scope": "read:user,public_repo",
        "token_type": "bearer",
    }
    mock_resp.raise_for_status = MagicMock()

    with patch("httpx.Client.post", return_value=mock_resp) as mock_post:
        result = exchange_code_for_token("valid_github_code")
        assert result["access_token"] == "gho_mock_access_token_123"
        assert result["scope"] == "read:user,public_repo"


def test_fetch_github_user_profile():
    mock_resp = MagicMock()
    mock_resp.json.return_value = {
        "id": 1234567,
        "login": "testuser",
        "name": "Test User",
        "avatar_url": "https://avatars.githubusercontent.com/u/1234567",
        "html_url": "https://github.com/testuser",
        "public_repos": 15,
    }
    mock_resp.raise_for_status = MagicMock()

    with patch("httpx.Client.get", return_value=mock_resp):
        profile = fetch_github_user_profile("gho_test_token")
        assert profile["login"] == "testuser"
        assert profile["id"] == 1234567
        assert profile["public_repos"] == 15


def test_revoke_github_token_success():
    mock_resp = MagicMock()
    mock_resp.status_code = 204

    with patch("httpx.Client.request", return_value=mock_resp):
        assert revoke_github_token("gho_token_to_revoke") is True


def test_revoke_github_token_failure_handled_gracefully():
    # If GitHub returns 404 or network fails, must return False without crashing
    with patch("httpx.Client.request", side_effect=Exception("Network timeout")):
        assert revoke_github_token("gho_token_to_revoke") is False


def test_save_and_get_connection_status():
    mock_conn = MagicMock()
    mock_cur = MagicMock()

    # Column description for cursor
    mock_cur.description = [
        MagicMock(name="id"),
        MagicMock(name="user_id"),
        MagicMock(name="provider"),
        MagicMock(name="account_id"),
        MagicMock(name="account_username"),
        MagicMock(name="account_display_name"),
        MagicMock(name="avatar_url"),
        MagicMock(name="profile_url"),
        MagicMock(name="public_repos_count"),
        MagicMock(name="scope"),
        MagicMock(name="created_at"),
        MagicMock(name="updated_at"),
    ]
    mock_cur.description[0].name = "id"
    mock_cur.description[1].name = "user_id"
    mock_cur.description[2].name = "provider"
    mock_cur.description[3].name = "account_id"
    mock_cur.description[4].name = "account_username"
    mock_cur.description[5].name = "account_display_name"
    mock_cur.description[6].name = "avatar_url"
    mock_cur.description[7].name = "profile_url"
    mock_cur.description[8].name = "public_repos_count"
    mock_cur.description[9].name = "scope"
    mock_cur.description[10].name = "created_at"
    mock_cur.description[11].name = "updated_at"

    mock_cur.fetchone.return_value = (
        uuid4(),
        TEST_USER_ID,
        "github",
        "12345",
        "octocat",
        "The Octocat",
        "https://avatar.url",
        "https://github.com/octocat",
        8,
        "read:user,public_repo",
        "2026-11-24T00:00:00Z",
        "2026-11-24T00:00:00Z",
    )
    mock_conn.cursor.return_value.__enter__.return_value = mock_cur

    with patch("app.services.github.connection_service.get_db_connection") as mock_get_db:
        mock_get_db.return_value.__enter__.return_value = mock_conn

        profile_data = {
            "id": 12345,
            "login": "octocat",
            "name": "The Octocat",
            "avatar_url": "https://avatar.url",
            "html_url": "https://github.com/octocat",
            "public_repos": 8,
        }

        saved = save_connected_account(
            user_id=TEST_USER_ID,
            profile_data=profile_data,
            raw_access_token="gho_raw_secret_token",
            scope="read:user,public_repo",
        )

        assert saved["account_username"] == "octocat"
        # Confirm encrypted token is NOT returned in status/saved dict
        assert "encrypted_access_token" not in saved

        # Now test get_connection_status
        status = get_connection_status(TEST_USER_ID)
        assert status["connected"] is True
        assert status["account_username"] == "octocat"


def test_delete_connected_account():
    mock_conn = MagicMock()
    mock_cur = MagicMock()
    mock_cur.fetchone.return_value = (uuid4(),)
    mock_conn.cursor.return_value.__enter__.return_value = mock_cur

    with patch("app.services.github.connection_service.get_db_connection") as mock_get_db:
        mock_get_db.return_value.__enter__.return_value = mock_conn
        assert delete_connected_account(TEST_USER_ID) is True
