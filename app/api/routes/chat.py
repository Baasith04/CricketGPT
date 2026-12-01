import logging

from fastapi import APIRouter, Depends, HTTPException

from app.ai.github_guard import UNCONNECTED_GITHUB_MESSAGE, is_github_relevant
from app.ai.ipl_guard import IPL_RESTRICTION_MESSAGE, is_ipl_relevant
from app.ai.query_router.router import route_question
from app.ai.tools.github_mcp_tools import create_github_mcp_tools
from app.api.error_logging import log_sanitized_exception, sanitize_sensitive_text
from app.api.rate_limit import rate_limit_chat
from app.core.security import AuthenticatedUser, get_current_user
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.conversations.conversation_service import (
    add_message,
    create_conversation,
    get_conversation,
    get_conversation_messages,
)
from app.services.github.connection_service import get_connection_status, get_decrypted_access_token

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["Chat"])


def _try_langchain(
    question: str,
    tools: list | None = None,
    history: list | None = None,
) -> str | None:
    """
    Attempt to answer via the LangChain tool-calling agent.
    Returns the answer string on success, or None to fall through to route_question().
    This function never raises — all exceptions are caught and logged.
    """
    try:
        from app.ai.llm.langchain_config import get_langchain_config
        cfg = get_langchain_config()
        if tools is not None and not getattr(cfg, "enabled", False):
            from dataclasses import replace
            cfg = replace(cfg, enabled=True)
        elif not cfg.enabled:
            return None

        from app.ai.langchain_agent import run_with_tools
        result = run_with_tools(question, cfg, tools=tools, history=history)
        if result and result.get("answer"):
            logger.info(
                "[GitHub MCP] Final AI response generated (length: %d, provider: %s)",
                len(result["answer"]),
                result.get("provider", "unknown"),
            )
            return result["answer"]
    except Exception as exc:
        log_sanitized_exception(logger, "LangChain agent error (falling through to legacy router)", exc)
    return None


@router.post(
    "/chat",
    response_model=ChatResponse,
)
def chat(
    request: ChatRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    _rate_limit: None = Depends(rate_limit_chat),
):
    try:
        conversation_id = request.conversation_id
        trusted_history = None

        # 1. Resolve or verify existing conversation
        if conversation_id is not None:
            conv = get_conversation(conversation_id, current_user.id)
            if not conv:
                raise HTTPException(
                    status_code=404,
                    detail="Conversation not found.",
                )
            raw_msgs = get_conversation_messages(conversation_id, current_user.id)
            if raw_msgs:
                trusted_history = [
                    {"role": m["role"], "content": m["content"]}
                    for m in raw_msgs
                ]

        # 2. Determine conversation history to pass to IPL relevance guard
        # Prefer trusted database-stored history when conversation exists; fall back to client payload
        effective_history = (
            trusted_history
            if trusted_history is not None
            else (request.conversation_history or request.history)
        )

        # 3. Check for GitHub intent and route to GitHub MCP agent if relevant
        if is_github_relevant(request.question, effective_history):
            logger.info("[GitHub MCP] GitHub intent detected for question: %s", request.question)
            logger.info("[GitHub MCP] User authenticated: %s", current_user.id)
            conn_status = get_connection_status(current_user.id)
            if not conn_status.get("connected"):
                return ChatResponse(
                    question=request.question,
                    answer=UNCONNECTED_GITHUB_MESSAGE,
                    conversation_id=conversation_id,
                )

            token = get_decrypted_access_token(current_user.id)
            if not token:
                return ChatResponse(
                    question=request.question,
                    answer="Your GitHub connection appears to be invalid or expired. Please reconnect your GitHub account in Connected Apps.",
                    conversation_id=conversation_id,
                )

            logger.info("[GitHub MCP] GitHub account connected: %s", conn_status.get("account_username"))

            if conversation_id is None:
                try:
                    title = request.question[:50].strip() or "GitHub Exploration"
                    new_conv = create_conversation(user_id=current_user.id, title=title)
                    conversation_id = new_conv["id"]
                except Exception as exc:
                    logger.warning("Could not create persistent conversation for GitHub query: %s", exc)
                    conversation_id = None

            if conversation_id is not None:
                try:
                    add_message(
                        conversation_id=conversation_id,
                        user_id=current_user.id,
                        role="user",
                        content=request.question,
                    )
                except Exception as exc:
                    logger.warning("Could not persist user message: %s", exc)

            github_tools = create_github_mcp_tools(token=token)
            logger.info("[GitHub MCP] MCP client initialized with %d tools", len(github_tools))
            answer = _try_langchain(request.question, tools=github_tools, history=effective_history)
            if answer is None:
                username = conn_status.get("account_username") or "user"
                q_lower = request.question.lower().strip()
                if any(w in q_lower for w in ("explore", "list", "repos", "what can you do", "help", "hi", "hello", "hey", "connect")):
                    answer = (
                        f"I connected to your GitHub account (@{username}). "
                        "What would you like to explore? You can ask me to list your repositories, "
                        "search code, check recent commits, or view issues and pull requests."
                    )
                else:
                    answer = (
                        f"I connected to your GitHub account (@{username}), but I encountered an error "
                        "or could not complete the requested repository operation. "
                        "Please check that the repository name is spelled correctly and that your connected account has permission to view it."
                    )

            if conversation_id is not None:
                try:
                    add_message(
                        conversation_id=conversation_id,
                        user_id=current_user.id,
                        role="assistant",
                        content=answer,
                    )
                except Exception as exc:
                    logger.warning("Could not persist assistant message: %s", exc)

            return ChatResponse(
                question=request.question,
                answer=answer,
                conversation_id=conversation_id,
            )

        # 4. Enforce IPL-only domain boundary before any tools, SQL, or RAG
        if not is_ipl_relevant(request.question, effective_history):
            # For out-of-domain questions:
            # - Do not create a conversation if one doesn't exist.
            # - Do not persist out-of-scope messages so stored context is not polluted.
            return ChatResponse(
                question=request.question,
                answer=IPL_RESTRICTION_MESSAGE,
                conversation_id=conversation_id,
            )

        # 4. If conversation_id is None, create a new conversation for this session
        if conversation_id is None:
            try:
                title = request.question[:50].strip() or "New Conversation"
                new_conv = create_conversation(user_id=current_user.id, title=title)
                conversation_id = new_conv["id"]
            except Exception as exc:
                logger.warning("Could not create persistent conversation: %s", exc)
                conversation_id = None

        # 5. Save the user message to persistent storage (if conversation exists)
        if conversation_id is not None:
            try:
                add_message(
                    conversation_id=conversation_id,
                    user_id=current_user.id,
                    role="user",
                    content=request.question,
                )
            except Exception as exc:
                logger.warning("Could not persist user message: %s", exc)

        # 6. Try LangChain tool-calling agent (no-op when LANGCHAIN_ENABLED=false)
        answer = _try_langchain(request.question, history=effective_history)

        # 7. Fall back to deterministic SQL/RAG router (always works)
        if answer is None:
            answer = route_question(request.question)

        # 8. Only after successful generation, save the assistant message
        if conversation_id is not None:
            try:
                add_message(
                    conversation_id=conversation_id,
                    user_id=current_user.id,
                    role="assistant",
                    content=answer,
                )
            except Exception as exc:
                logger.warning("Could not persist assistant message: %s", exc)

        return ChatResponse(
            question=request.question,
            answer=answer,
            conversation_id=conversation_id,
        )

    except ValueError as exc:
        log_sanitized_exception(logger, "Validation error in POST /api/chat", exc)
        raise HTTPException(
            status_code=400,
            detail=sanitize_sensitive_text(str(exc)),
        ) from exc

    except Exception as exc:
        log_sanitized_exception(logger, "Unhandled error in POST /api/chat", exc)
        raise HTTPException(
            status_code=500,
            detail="Unable to process your question.",
        ) from exc
