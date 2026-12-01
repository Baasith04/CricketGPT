"""
Integration tests for GitHub MCP Chat Routing in CricketGPT.

Verifies:
- Unconnected user asking about GitHub receives guidance to link their account.
- Connected user asking about GitHub triggers per-user MCP client and LangChain tool calling.
- Unrelated questions (cooking, football) are rejected by IPL guard.
- IPL cricket queries continue to route to existing IPL pipeline unchanged.
"""

from uuid import UUID
from unittest.mock import MagicMock, patch
import pytest
from starlette.testclient import TestClient

from app.ai.github_guard import UNCONNECTED_GITHUB_MESSAGE
from app.ai.ipl_guard import IPL_RESTRICTION_MESSAGE
from app.api.rate_limit import reset_rate_limiter
from app.core.security import AuthenticatedUser, get_current_user
from app.main import app


@pytest.fixture
def test_user():
    return AuthenticatedUser(
        id=UUID("11111111-1111-1111-1111-111111111111"),
        email="test_mcp@cricketgpt.com",
        role="authenticated",
    )


@pytest.fixture
def client(test_user):
    app.dependency_overrides[get_current_user] = lambda: test_user
    reset_rate_limiter()
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    reset_rate_limiter()


@patch("app.api.routes.chat.get_connection_status")
def test_github_query_when_unconnected(mock_conn_status, client):
    """When user has not connected GitHub, chat provides friendly guidance to link account."""
    mock_conn_status.return_value = {"connected": False, "provider": "github"}

    response = client.post(
        "/api/chat",
        json={"question": "What are my repositories on GitHub?"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["answer"] == UNCONNECTED_GITHUB_MESSAGE


@patch("app.api.routes.chat.get_connection_status")
@patch("app.api.routes.chat.get_decrypted_access_token")
@patch("app.api.routes.chat._try_langchain")
@patch("app.api.routes.chat.create_conversation")
@patch("app.api.routes.chat.add_message")
def test_github_query_when_connected(
    mock_add_msg,
    mock_create_conv,
    mock_try_lc,
    mock_get_token,
    mock_conn_status,
    client,
):
    """When connected, user's query triggers LangChain with GitHub MCP tools."""
    mock_conn_status.return_value = {
        "connected": True,
        "provider": "github",
        "account_username": "Baasith04",
    }
    mock_get_token.return_value = "ghp_valid_test_token"
    mock_create_conv.return_value = {"id": "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"}
    mock_try_lc.return_value = "You own 16 repositories including CricketGPT and money-manager."

    response = client.post(
        "/api/chat",
        json={"question": "Show me my GitHub repositories"},
    )

    assert response.status_code == 200
    data = response.json()
    assert "CricketGPT" in data["answer"]
    assert mock_try_lc.called
    # Verify tools were passed to _try_langchain
    call_args = mock_try_lc.call_args
    assert "tools" in call_args.kwargs
    tools = call_args.kwargs["tools"]
    assert any(t.name == "github_search_repositories" for t in tools)


@patch("app.api.routes.chat.get_connection_status")
@patch("app.api.routes.chat.get_decrypted_access_token")
@patch("app.api.routes.chat._try_langchain")
@patch("app.api.routes.chat.create_conversation")
def test_github_query_fallback_when_langchain_none(
    mock_create_conv,
    mock_try_lc,
    mock_get_token,
    mock_conn_status,
    client,
):
    """When LangChain returns None, a helpful connected account prompt is returned."""
    mock_conn_status.return_value = {
        "connected": True,
        "provider": "github",
        "account_username": "Baasith04",
    }
    mock_get_token.return_value = "ghp_valid_test_token"
    mock_create_conv.return_value = {"id": "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"}
    mock_try_lc.return_value = None

    response = client.post(
        "/api/chat",
        json={"question": "Check my GitHub repos"},
    )

    assert response.status_code == 200
    data = response.json()
    assert "Baasith04" in data["answer"]
    assert "explore" in data["answer"]


def test_unrelated_query_rejected_by_ipl_guard(client):
    """General queries unrelated to IPL or GitHub are rejected with standard restriction message."""
    response = client.post(
        "/api/chat",
        json={"question": "How do I make chocolate cake?"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["answer"] == IPL_RESTRICTION_MESSAGE


@patch("app.api.routes.chat.route_question")
@patch("app.api.routes.chat.create_conversation")
@patch("app.api.routes.chat.add_message")
def test_ipl_query_routes_to_ipl_pipeline(
    mock_add_msg,
    mock_create_conv,
    mock_route_question,
    client,
):
    """IPL cricket questions continue to route to the IPL question router."""
    mock_create_conv.return_value = {"id": "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"}
    mock_route_question.return_value = "Virat Kohli scored 741 runs in IPL 2024 to win the Orange Cap."

    response = client.post(
        "/api/chat",
        json={"question": "Who won the Orange Cap in IPL 2024 and how many runs did he score?"},
    )

    assert response.status_code == 200
    data = response.json()
    assert "Virat Kohli" in data["answer"]
    assert mock_route_question.called
