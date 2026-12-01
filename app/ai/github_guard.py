"""
CricketGPT — GitHub Intent and Relevance Guard.

Determines whether a user's question relates to GitHub repositories, code,
commits, issues, or connected GitHub accounts.
"""

from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional, Tuple, Union

logger = logging.getLogger(__name__)

# Patterns that indicate a user inquiry about GitHub
GITHUB_INTENT_PATTERNS = [
    r"\bgithub\b",
    r"\bgit\b",
    r"\brepo(?:s|sitory|sitories)?\b",
    r"\bcommit(?:s)?\b",
    r"\bpull\s+request(?:s)?\b",
    r"\bpr(?:s)?\b",
    r"\bissue(?:s)?\b",
    r"\bbranch(?:es)?\b",
    r"\bcodebase\b",
    r"\bclone\b",
    r"\bfork(?:s|ed)?\b",
    r"\bmy\s+code\b",
    r"\bmy\s+projects?\b",
    r"\bsource\s+(?:code|files?)\b",
    r"\b(?:package\.json|requirements\.txt|pyproject\.toml|pom\.xml|dockerfile|readme(?:\.md)?)\b",
    r"\bfolder\s+structure\b",
    r"\bdirectory\s+structure\b",
    r"\bapi\s+endpoints?\b",
    r"\bbackend\s+architecture\b",
    r"\bfrontend\s+architecture\b",
    r"\bmoney[-_]manager\b",
    # Repository slug: owner/repo (contains letters and slash)
    r"\b(?=[a-zA-Z0-9_.-]*[a-zA-Z])[a-zA-Z0-9_.-]+/(?=[a-zA-Z0-9_.-]*[a-zA-Z])[a-zA-Z0-9_.-]+\b",
]

_COMPILED_PATTERNS = [re.compile(p, re.IGNORECASE) for p in GITHUB_INTENT_PATTERNS]

UNCONNECTED_GITHUB_MESSAGE = (
    "You asked about GitHub, but your GitHub account is not connected yet. "
    "Please visit the Connected Apps section in your Account settings to link your GitHub account."
)


def is_github_relevant(
    question: Optional[str],
    conversation_history: Optional[List[Union[Dict[str, Any], Tuple[str, str]]]] = None,
) -> bool:
    """
    Check if the query or active conversation is asking about GitHub,
    repositories, commits, issues, PRs, or source code.
    """
    if not question or not question.strip():
        return False

    q_lower = question.strip().lower()
    for pattern in _COMPILED_PATTERNS:
        if pattern.search(q_lower):
            return True

    # Check conversation history context if current question looks like a follow-up
    if conversation_history:
        recent = conversation_history[-2:]
        for item in recent:
            content = ""
            if isinstance(item, dict):
                content = item.get("content", "")
            elif isinstance(item, (list, tuple)) and len(item) >= 2:
                content = item[1]
            if content and any(p.search(content.lower()) for p in _COMPILED_PATTERNS):
                if any(w in q_lower for w in ("what", "how", "show", "tell", "explain", "analyze", "why", "structure", "architecture", "files", "endpoints", "database", "stack", "frontend", "backend")):
                    return True

    return False
