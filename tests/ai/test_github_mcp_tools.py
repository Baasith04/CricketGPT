"""
Tests for LangChain Read-Only GitHub MCP Tools.

Verifies:
- Tool instantiation with user token
- Input schemas and validation
- Execution routing to MCP client
- Untrusted content wrapping in tool results
"""

from unittest.mock import patch
import pytest

from app.ai.tools.github_mcp_tools import (
    GitHubGetCommitTool,
    GitHubGetFileContentsTool,
    GitHubGetMeTool,
    GitHubListBranchesTool,
    GitHubListCommitsTool,
    GitHubListIssuesTool,
    GitHubListPullRequestsTool,
    GitHubSearchCodeTool,
    GitHubSearchRepositoriesTool,
    create_github_mcp_tools,
)


def test_create_github_mcp_tools_requires_token():
    """create_github_mcp_tools requires a valid token string."""
    with pytest.raises(ValueError, match="valid GitHub token"):
        create_github_mcp_tools("")


def test_create_github_mcp_tools_returns_all_tools():
    """Verifies that all 9 expected read-only LangChain tools are instantiated."""
    tools = create_github_mcp_tools("ghp_test_token_123")
    tool_names = [t.name for t in tools]

    assert len(tools) == 9
    assert "github_search_repositories" in tool_names
    assert "github_get_file_contents" in tool_names
    assert "github_list_commits" in tool_names
    assert "github_get_commit" in tool_names
    assert "github_list_issues" in tool_names
    assert "github_list_pull_requests" in tool_names
    assert "github_search_code" in tool_names
    assert "github_get_me" in tool_names
    assert "github_list_branches" in tool_names


@patch("app.ai.tools.github_mcp_tools.execute_github_tool_for_token")
def test_search_repositories_tool_execution(mock_execute):
    """Tool invocation delegates to execute_github_tool_for_token."""
    mock_execute.return_value = "[GITHUB_DATA_START: search_repositories]\nrepo1\n[GITHUB_DATA_END: search_repositories]"

    tool = GitHubSearchRepositoriesTool(token="ghp_test")
    res = tool.invoke({"query": "user:Baasith04"})

    assert "repo1" in res
    assert "[GITHUB_DATA_START: search_repositories]" in res


@patch("app.ai.tools.github_mcp_tools.execute_github_tool_for_token")
def test_get_file_contents_tool_execution(mock_execute):
    """Get file contents tool invokes correctly."""
    mock_execute.return_value = "[GITHUB_DATA_START: get_file_contents]\nprint('hello')\n[GITHUB_DATA_END: get_file_contents]"

    tool = GitHubGetFileContentsTool(token="ghp_test")
    res = tool.invoke({"owner": "Baasith04", "repo": "money-manager", "path": "main.py"})

    assert "print('hello')" in res


@patch("app.ai.tools.github_mcp_tools.execute_github_tool_for_token")
def test_list_commits_tool_execution(mock_execute):
    """List commits tool invokes correctly."""
    mock_execute.return_value = "[GITHUB_DATA_START: list_commits]\nCommit: Initial commit\n[GITHUB_DATA_END: list_commits]"

    tool = GitHubListCommitsTool(token="ghp_test")
    res = tool.invoke({"owner": "Baasith04", "repo": "money-manager"})

    assert "Initial commit" in res


@patch("app.ai.tools.github_mcp_tools.execute_github_tool_for_token")
def test_tool_handles_execution_error(mock_execute):
    """Tool execution error returns safe descriptive string."""
    mock_execute.side_effect = RuntimeError("Subprocess crashed")

    tool = GitHubListIssuesTool(token="ghp_test")
    res = tool.invoke({"owner": "Baasith04", "repo": "money-manager"})

    assert "[GitHub MCP Tool error:" in res
    assert "RuntimeError" in res
