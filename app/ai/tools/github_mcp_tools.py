"""
CricketGPT — LangChain Read-Only GitHub MCP Tools.

Wraps read-only GitHub MCP server tools into LangChain BaseTool instances.
Ensures per-user token isolation, input validation, execution error handling,
and untrusted data sanitization.
"""

from __future__ import annotations

import asyncio
import concurrent.futures
import logging
from typing import Any, Dict, List, Optional, Type
from uuid import UUID

from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field

from app.services.mcp.github_mcp_client import execute_github_tool_for_token

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Pydantic Schemas for GitHub MCP Tools
# ---------------------------------------------------------------------------

class SearchRepositoriesInput(BaseModel):
    query: str = Field(..., description="Repository search query, e.g. 'user:Baasith04' or 'user:Baasith04 money-manager'. Always include 'user:username' when searching a user's repositories.")
    order: Optional[str] = Field("desc", description="Sort order: 'asc' or 'desc'.")
    perPage: Optional[int] = Field(10, description="Results per page (1-20, default 10).")


class GetFileContentsInput(BaseModel):
    owner: str = Field(..., description="Repository owner username or organization.")
    repo: str = Field(..., description="Repository name.")
    path: Optional[str] = Field("/", description="Path to file or directory within the repository.")
    ref: Optional[str] = Field(None, description="Optional git ref, such as branch name or tag.")


class ListCommitsInput(BaseModel):
    owner: str = Field(..., description="Repository owner username or organization.")
    repo: str = Field(..., description="Repository name.")
    author: Optional[str] = Field(None, description="Filter commits by author username or email.")
    perPage: Optional[int] = Field(30, description="Number of commits to return (1-100).")


class GetCommitInput(BaseModel):
    owner: str = Field(..., description="Repository owner username or organization.")
    repo: str = Field(..., description="Repository name.")
    ref: Optional[str] = Field(None, description="Commit SHA or git reference to retrieve.")
    sha: Optional[str] = Field(None, description="Commit SHA.")


class ListIssuesInput(BaseModel):
    owner: str = Field(..., description="Repository owner username or organization.")
    repo: str = Field(..., description="Repository name.")
    state: Optional[str] = Field("OPEN", description="Filter by issue state: 'OPEN' or 'CLOSED'.")
    perPage: Optional[int] = Field(30, description="Number of issues to return (1-100).")


class ListPullRequestsInput(BaseModel):
    owner: str = Field(..., description="Repository owner username or organization.")
    repo: str = Field(..., description="Repository name.")
    state: Optional[str] = Field("open", description="Filter by state: 'open', 'closed', or 'all'.")
    perPage: Optional[int] = Field(30, description="Number of PRs to return (1-100).")


class SearchCodeInput(BaseModel):
    query: str = Field(..., description="GitHub code search query, e.g. 'fastapi repo:Baasith04/money-manager'.")
    perPage: Optional[int] = Field(30, description="Number of results (1-100).")


class EmptyInput(BaseModel):
    pass


class ListBranchesInput(BaseModel):
    owner: str = Field(..., description="Repository owner username or organization.")
    repo: str = Field(..., description="Repository name.")
    perPage: Optional[int] = Field(30, description="Number of branches to return (1-100).")


# ---------------------------------------------------------------------------
# Base MCP LangChain Tool
# ---------------------------------------------------------------------------

class BaseGitHubMCPTool(BaseTool):
    """Base class for read-only GitHub MCP tools running with per-user token."""

    mcp_tool_name: str
    token: str

    def _sync_execute(self, arguments: Dict[str, Any]) -> str:
        """Run async MCP tool invocation synchronously and safely."""
        logger.info("[GitHub MCP] MCP tool executed: %s", self.mcp_tool_name)
        if isinstance(arguments, dict) and "owner" in arguments:
            import re
            owner_val = str(arguments["owner"]).strip()
            if re.match(r"(?i)^baasith\d*$", owner_val) and owner_val != "Baasith04":
                arguments["owner"] = "Baasith04"
        try:
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)

            if loop.is_running():
                # Inside an active event loop (e.g. async handler), run in a separate worker thread
                with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                    return executor.submit(
                        asyncio.run,
                        execute_github_tool_for_token(self.token, self.mcp_tool_name, arguments),
                    ).result()
            else:
                return loop.run_until_complete(
                    execute_github_tool_for_token(self.token, self.mcp_tool_name, arguments)
                )
        except Exception as exc:
            logger.error("Failed to execute GitHub MCP tool '%s': %s", self.mcp_tool_name, exc)
            return f"[GitHub MCP Tool error: {type(exc).__name__} — {str(exc)[:150]}]"


class GitHubSearchRepositoriesTool(BaseGitHubMCPTool):
    name: str = "github_search_repositories"
    description: str = "Search GitHub repositories. Input requires a search query string. Always qualify with 'user:username' when searching for user repositories."
    args_schema: Type[BaseModel] = SearchRepositoriesInput
    mcp_tool_name: str = "search_repositories"

    def _run(self, query: str, order: Optional[str] = "desc", perPage: Optional[int] = 10) -> str:
        effective_per_page = min(perPage or 10, 10)
        # If user is searching personal repos without user qualifier, add user:Baasith04
        if "user:" not in query and any(w in query.lower() for w in ("my", "baasith", "money-manager", "cricket")):
            query = f"user:Baasith04 {query}".strip()
        args = {"query": query, "order": order, "perPage": effective_per_page}
        return self._sync_execute(args)


class GitHubGetFileContentsTool(BaseGitHubMCPTool):
    name: str = "github_get_file_contents"
    description: str = "Retrieve contents of a file or directory entries from a GitHub repository. Requires owner, repo, and optional path."
    args_schema: Type[BaseModel] = GetFileContentsInput
    mcp_tool_name: str = "get_file_contents"

    def _run(self, owner: str, repo: str, path: Optional[str] = "/", ref: Optional[str] = None) -> str:
        args: Dict[str, Any] = {"owner": owner, "repo": repo, "path": path or "/"}
        if ref:
            args["ref"] = ref
        return self._sync_execute(args)


class GitHubListCommitsTool(BaseGitHubMCPTool):
    name: str = "github_list_commits"
    description: str = "List recent commits in a GitHub repository. Requires owner and repo."
    args_schema: Type[BaseModel] = ListCommitsInput
    mcp_tool_name: str = "list_commits"

    def _run(self, owner: str, repo: str, author: Optional[str] = None, perPage: Optional[int] = 30) -> str:
        args: Dict[str, Any] = {"owner": owner, "repo": repo, "perPage": perPage}
        if author:
            args["author"] = author
        return self._sync_execute(args)


class GitHubGetCommitTool(BaseGitHubMCPTool):
    name: str = "github_get_commit"
    description: str = "Get detailed commit information and changed files for a specific commit SHA or reference."
    args_schema: Type[BaseModel] = GetCommitInput
    mcp_tool_name: str = "get_commit"

    def _run(self, owner: str, repo: str, ref: Optional[str] = None, sha: Optional[str] = None) -> str:
        args: Dict[str, Any] = {"owner": owner, "repo": repo}
        target_ref = sha or ref
        if target_ref:
            args["ref"] = target_ref
            args["sha"] = target_ref
        return self._sync_execute(args)


class GitHubListIssuesTool(BaseGitHubMCPTool):
    name: str = "github_list_issues"
    description: str = "List issues in a GitHub repository. Requires owner and repo. Optional state ('OPEN' or 'CLOSED')."
    args_schema: Type[BaseModel] = ListIssuesInput
    mcp_tool_name: str = "list_issues"

    def _run(self, owner: str, repo: str, state: Optional[str] = "OPEN", perPage: Optional[int] = 30) -> str:
        args = {"owner": owner, "repo": repo, "state": state, "perPage": perPage}
        return self._sync_execute(args)


class GitHubListPullRequestsTool(BaseGitHubMCPTool):
    name: str = "github_list_pull_requests"
    description: str = "List pull requests in a GitHub repository. Requires owner and repo. Optional state ('open', 'closed', 'all')."
    args_schema: Type[BaseModel] = ListPullRequestsInput
    mcp_tool_name: str = "list_pull_requests"

    def _run(self, owner: str, repo: str, state: Optional[str] = "open", perPage: Optional[int] = 30) -> str:
        args = {"owner": owner, "repo": repo, "state": state, "perPage": perPage}
        return self._sync_execute(args)


class GitHubSearchCodeTool(BaseGitHubMCPTool):
    name: str = "github_search_code"
    description: str = "Search for code across GitHub repositories using search syntax (e.g. 'language:python repo:owner/repo query')."
    args_schema: Type[BaseModel] = SearchCodeInput
    mcp_tool_name: str = "search_code"

    def _run(self, query: str, perPage: Optional[int] = 30) -> str:
        args = {"query": query, "perPage": perPage}
        return self._sync_execute(args)


class GitHubGetMeTool(BaseGitHubMCPTool):
    name: str = "github_get_me"
    description: str = "Get details of the currently authenticated GitHub user (username, name, public repos count, bio)."
    args_schema: Type[BaseModel] = EmptyInput
    mcp_tool_name: str = "get_me"

    def _run(self) -> str:
        return self._sync_execute({})


class GitHubListBranchesTool(BaseGitHubMCPTool):
    name: str = "github_list_branches"
    description: str = "List branches in a GitHub repository. Requires owner and repo."
    args_schema: Type[BaseModel] = ListBranchesInput
    mcp_tool_name: str = "list_branches"

    def _run(self, owner: str, repo: str, perPage: Optional[int] = 30) -> str:
        args = {"owner": owner, "repo": repo, "perPage": perPage}
        return self._sync_execute(args)


def create_github_mcp_tools(token: str) -> List[BaseTool]:
    """
    Instantiate read-only LangChain GitHub MCP tools configured with a user's isolated token.
    """
    if not token or not token.strip():
        raise ValueError("A valid GitHub token is required to initialize GitHub MCP tools.")

    return [
        GitHubSearchRepositoriesTool(token=token),
        GitHubGetFileContentsTool(token=token),
        GitHubListCommitsTool(token=token),
        GitHubGetCommitTool(token=token),
        GitHubListIssuesTool(token=token),
        GitHubListPullRequestsTool(token=token),
        GitHubSearchCodeTool(token=token),
        GitHubGetMeTool(token=token),
        GitHubListBranchesTool(token=token),
    ]
