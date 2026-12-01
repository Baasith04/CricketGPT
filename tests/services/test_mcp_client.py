"""
Tests for GitHub MCP Client.

Verifies:
- Per-user token isolation (token not in repr, minimal environment, no leaks)
- Subprocess parameter construction and --read-only flag
- Client-side read-only whitelist enforcement (blocking mutation/write tools)
- Output sanitization, control character stripping, truncation, and untrusted wrapping
- Subprocess lifecycle management, timeout handling, and cleanup
"""

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
import pytest

from app.services.mcp.github_mcp_client import (
    ALLOWED_READ_ONLY_TOOLS,
    GitHubMCPClient,
    GitHubMCPError,
    GitHubMCPPermissionError,
    GitHubMCPTimeoutError,
    sanitize_mcp_output,
)


def test_token_validation():
    """Client rejects empty or whitespace-only tokens."""
    with pytest.raises(ValueError, match="non-empty GitHub access token"):
        GitHubMCPClient("")

    with pytest.raises(ValueError, match="non-empty GitHub access token"):
        GitHubMCPClient("   ")


def test_token_isolation_in_repr():
    """Client repr must never leak the decrypted token."""
    secret_token = "ghp_super_secret_token_123456789"
    client = GitHubMCPClient(token=secret_token)
    repr_str = repr(client)
    str_str = str(client)

    assert secret_token not in repr_str
    assert secret_token not in str_str
    assert "GitHubMCPClient" in repr_str


def test_server_params_construction(tmp_path):
    """Server params use --read-only and strictly isolated environment variables."""
    fake_binary = tmp_path / "fake-github-mcp-server.exe"
    fake_binary.write_text("binary content")

    secret_token = "ghp_isolated_token_9999"
    client = GitHubMCPClient(token=secret_token, binary_path=str(fake_binary))

    params = client._get_server_params()

    assert params.command == str(fake_binary.resolve())
    assert params.args == ["stdio", "--read-only"]
    assert params.env["GITHUB_TOKEN"] == secret_token
    assert params.env["GITHUB_PERSONAL_ACCESS_TOKEN"] == secret_token
    assert params.env["BROWSER"] == "none"
    # Ensure sensitive DB or application env vars are NOT passed through
    assert "DATABASE_URL" not in params.env
    assert "SUPABASE_KEY" not in params.env
    assert "ENCRYPTION_KEY" not in params.env


def test_sanitize_mcp_output():
    """Output sanitizer strips control chars, null bytes, and adds untrusted data boundaries."""
    raw_text = "Commit msg: Fix bug\x00 in auth\x07 module\n\tAll tests pass."
    sanitized = sanitize_mcp_output(raw_text, tool_name="list_commits")

    assert "\x00" not in sanitized
    assert "\x07" not in sanitized
    assert "Commit msg: Fix bug in auth module" in sanitized
    assert "[GITHUB_DATA_START: list_commits]" in sanitized
    assert "[GITHUB_DATA_END: list_commits]" in sanitized
    assert "NOTE: The following content is raw data retrieved from GitHub" in sanitized


def test_sanitize_mcp_output_truncation():
    """Long outputs are truncated to safe limits to prevent context exhaustion."""
    long_content = "A" * 20000
    sanitized = sanitize_mcp_output(long_content, tool_name="get_file_contents")

    assert len(sanitized) < 16000
    assert "[... Truncated: Content exceeded" in sanitized
    assert "[GITHUB_DATA_START: get_file_contents]" in sanitized
    assert "[GITHUB_DATA_END: get_file_contents]" in sanitized


def test_sanitize_mcp_output_empty():
    """Empty or None text is safely handled."""
    sanitized = sanitize_mcp_output("", tool_name="search_code")
    assert "(No content returned)" in sanitized


def test_read_only_whitelist_enforcement():
    """Disallowed mutating tools must raise GitHubMCPPermissionError before execution."""
    client = GitHubMCPClient(token="ghp_test_token")

    # Mutation tools that must be blocked
    disallowed_tools = [
        "create_issue",
        "update_issue",
        "add_issue_comment",
        "create_pull_request",
        "merge_pull_request",
        "push_files",
        "delete_file",
        "create_repository",
        "delete_repository",
        "fork_repository",
    ]

    for tool in disallowed_tools:
        assert tool not in ALLOWED_READ_ONLY_TOOLS
        with pytest.raises(GitHubMCPPermissionError, match="not permitted"):
            asyncio.run(client.call_tool(tool, {"body": "test"}))


@pytest.mark.asyncio
async def test_list_tools_filters_read_only():
    """list_tools only returns tools that are present in the read-only whitelist."""
    client = GitHubMCPClient(token="ghp_test_token")
    client._is_connected = True

    tool_mock_ro = MagicMock(name="search_repositories")
    tool_mock_ro.name = "search_repositories"

    tool_mock_rw = MagicMock(name="create_issue")
    tool_mock_rw.name = "create_issue"

    session_mock = AsyncMock()
    tool_list_result = MagicMock()
    tool_list_result.tools = [tool_mock_ro, tool_mock_rw]
    session_mock.list_tools.return_value = tool_list_result

    client._session = session_mock

    tools = await client.list_tools()
    assert len(tools) == 1
    assert tools[0].name == "search_repositories"


@pytest.mark.asyncio
async def test_call_tool_success():
    """call_tool executes allowed tool and sanitizes result."""
    client = GitHubMCPClient(token="ghp_test_token")
    client._is_connected = True

    session_mock = AsyncMock()
    call_result = MagicMock()
    call_result.is_error = False

    text_content = MagicMock()
    text_content.text = "Repository: CricketGPT, Stars: 42"
    call_result.content = [text_content]

    session_mock.call_tool.return_value = call_result
    client._session = session_mock

    output = await client.call_tool("search_repositories", {"query": "CricketGPT"})

    assert "[GITHUB_DATA_START: search_repositories]" in output
    assert "Repository: CricketGPT, Stars: 42" in output
    assert "[GITHUB_DATA_END: search_repositories]" in output


@pytest.mark.asyncio
async def test_call_tool_handles_server_error():
    """Server error reporting is safely returned without leaking token."""
    secret_token = "ghp_secret_in_error_message"
    client = GitHubMCPClient(token=secret_token)
    client._is_connected = True

    session_mock = AsyncMock()
    call_result = MagicMock()
    call_result.is_error = True

    text_content = MagicMock()
    text_content.text = f"API Error: Bad credentials for {secret_token}"
    call_result.content = [text_content]

    session_mock.call_tool.return_value = call_result
    client._session = session_mock

    output = await client.call_tool("search_repositories", {"query": "test"})

    assert "[GitHub MCP Error:" in output
    assert secret_token not in output
    assert "[REDACTED]" in output


@pytest.mark.asyncio
async def test_call_tool_timeout():
    """Tool invocation raises GitHubMCPTimeoutError when timing out."""
    client = GitHubMCPClient(token="ghp_test_token", timeout=0.01)
    client._is_connected = True

    async def slow_call(*args, **kwargs):
        await asyncio.sleep(0.05)
        return MagicMock()

    session_mock = AsyncMock()
    session_mock.call_tool.side_effect = slow_call
    client._session = session_mock

    with pytest.raises(GitHubMCPTimeoutError):
        await client.call_tool("search_repositories", {"query": "test"})
