"""
Integration and API route tests for /api/integrations/github/*
"""

import base64
from unittest.mock import MagicMock, patch
from uuid import UUID, uuid4
import pytest
from fastapi.testclient import TestClient

from app.core.security import AuthenticatedUser, get_current_user
from app.main import app

client = TestClient(app)

TEST_USER_ID = uuid4()
MOCK_USER = AuthenticatedUser(
    id=TEST_USER_ID,
    email="user@example.com",
    role="authenticated",
    full_name="CricketGPT User",
    provider="email",
)
DUMMY_KEY = base64.urlsafe_b64encode(b"01234567890123456789012345678901").decode("ascii")


@pytest.fixture(autouse=True)
def setup_env(monkeypatch):
    monkeypatch.setenv("GITHUB_CLIENT_ID", "mock_client_id")
    monkeypatch.setenv("GITHUB_CLIENT_SECRET", "mock_client_secret")
    monkeypatch.setenv("GITHUB_REDIRECT_URI", "http://localhost:8000/api/integrations/github/callback")
    monkeypatch.setenv("GITHUB_TOKEN_ENCRYPTION_KEY", DUMMY_KEY)
    monkeypatch.setenv("FRONTEND_URL", "http://localhost:5173")


def test_authorize_endpoint_requires_auth():
    app.dependency_overrides.clear()
    resp = client.get("/api/integrations/github/authorize")
    assert resp.status_code == 401


def test_authorize_endpoint_success():
    app.dependency_overrides[get_current_user] = lambda: MOCK_USER

    with patch("app.api.routes.github.create_oauth_authorization_url") as mock_create:
        mock_create.return_value = (
            "https://github.com/login/oauth/authorize?client_id=123&state=abc",
            "mock_state_abc",
            "mock_nonce_xyz",
        )
        resp = client.get("/api/integrations/github/authorize")
        assert resp.status_code == 200
        data = resp.json()
        assert "authorization_url" in data
        assert data["state"] == "mock_state_abc"
        # Verify cookie is set
        assert "cricket_gh_nonce" in resp.cookies

    app.dependency_overrides.clear()


def test_callback_cancelled_by_user():
    # When user cancels on GitHub: ?error=access_denied
    resp = client.get(
        "/api/integrations/github/callback?error=access_denied&error_description=User+cancelled",
        follow_redirects=False,
    )
    assert resp.status_code == 302
    assert "status=cancelled" in resp.headers["location"]
    assert "error_code=access_denied" in resp.headers["location"]


def test_callback_missing_parameters():
    resp = client.get("/api/integrations/github/callback", follow_redirects=False)
    assert resp.status_code == 302
    assert "status=error" in resp.headers["location"]
    assert "error_code=missing_parameters" in resp.headers["location"]


def test_callback_invalid_state():
    with patch("app.api.routes.github.consume_oauth_state", return_value=None):
        resp = client.get(
            "/api/integrations/github/callback?code=some_code&state=bad_state",
            follow_redirects=False,
        )
        assert resp.status_code == 302
        assert "status=error" in resp.headers["location"]
        assert "error_code=invalid_state" in resp.headers["location"]


def test_callback_success_flow():
    with patch("app.api.routes.github.consume_oauth_state", return_value=TEST_USER_ID), \
         patch("app.api.routes.github.exchange_code_for_token", return_value={"access_token": "gho_valid_123", "scope": "read:user,public_repo"}), \
         patch("app.api.routes.github.fetch_github_user_profile", return_value={"id": 999, "login": "testdev", "name": "Test Dev"}), \
         patch("app.api.routes.github.save_connected_account") as mock_save:

        resp = client.get(
            "/api/integrations/github/callback?code=valid_code&state=valid_state",
            cookies={"cricket_gh_nonce": "test_nonce"},
            follow_redirects=False,
        )

        assert resp.status_code == 302
        assert "status=success" in resp.headers["location"]
        assert mock_save.called
        assert mock_save.call_args[1]["user_id"] == TEST_USER_ID
        assert mock_save.call_args[1]["raw_access_token"] == "gho_valid_123"


def test_status_endpoint_disconnected():
    app.dependency_overrides[get_current_user] = lambda: MOCK_USER

    with patch("app.api.routes.github.get_connection_status", return_value={"connected": False, "provider": "github"}):
        resp = client.get("/api/integrations/github/status")
        assert resp.status_code == 200
        data = resp.json()
        assert data["connected"] is False
        assert data["provider"] == "github"

    app.dependency_overrides.clear()


def test_status_endpoint_connected():
    app.dependency_overrides[get_current_user] = lambda: MOCK_USER

    connected_data = {
        "connected": True,
        "provider": "github",
        "account_username": "octodev",
        "account_display_name": "Octo Dev",
        "avatar_url": "https://github.com/avatar.png",
        "profile_url": "https://github.com/octodev",
        "public_repos_count": 12,
        "scope": "read:user,public_repo",
        "created_at": "2026-11-24T10:00:00Z",
        "updated_at": "2026-11-24T10:00:00Z",
    }

    with patch("app.api.routes.github.get_connection_status", return_value=connected_data):
        resp = client.get("/api/integrations/github/status")
        assert resp.status_code == 200
        data = resp.json()
        assert data["connected"] is True
        assert data["account_username"] == "octodev"
        assert data["public_repos_count"] == 12
        # Ensure credentials are not present in response
        assert "encrypted_access_token" not in data
        assert "access_token" not in data

    app.dependency_overrides.clear()


def test_disconnect_endpoint():
    app.dependency_overrides[get_current_user] = lambda: MOCK_USER

    with patch("app.api.routes.github.get_decrypted_access_token", return_value="gho_test_token"), \
         patch("app.api.routes.github.revoke_github_token") as mock_revoke, \
         patch("app.api.routes.github.delete_connected_account") as mock_delete:

        resp = client.post("/api/integrations/github/disconnect")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "disconnected"
        assert data["success"] is True

        assert mock_revoke.called
        assert mock_delete.called
        assert mock_delete.call_args[0][0] == TEST_USER_ID

    app.dependency_overrides.clear()
