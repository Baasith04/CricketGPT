"""
CricketGPT LangChain Agent — Tool-calling orchestration layer.

This module sits ABOVE the existing route_question() pipeline.  When
LANGCHAIN_ENABLED=true the chat endpoint tries this agent first; if it
returns None for any reason the caller falls through to route_question()
unchanged.

Tool-calling loop
-----------------
1. Bind ALL_CRICKET_TOOLS to the first provider that supports tool calling.
2. Send the user question as a HumanMessage.
3. If the model returns tool calls, execute each tool, append ToolMessages,
   and continue the loop.
4. Stop when the model returns plain text, or after LANGCHAIN_MAX_TOOL_ITERATIONS.
5. Return the final assistant text, plus metadata for observability logging.

Safe fallback rules
-------------------
• Provider has no tool-calling support → return None (use legacy router).
• Any tool call raises → return a graceful error string as the tool result
  and continue (never crash the loop).
• Max iterations reached without a final answer → return None.
• Any unexpected exception → log sanitized, return None.
"""
from __future__ import annotations

import logging
import time
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Lazy imports so this module can be imported without crashing when LangChain
# is not installed or LANGCHAIN_ENABLED=false.
# ---------------------------------------------------------------------------


def _lc_imports() -> Tuple[Any, Any, Any, Any]:
    """Return (SystemMessage, HumanMessage, AIMessage, ToolMessage) or raise ImportError."""
    from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage  # type: ignore
    return SystemMessage, HumanMessage, AIMessage, ToolMessage


# ---------------------------------------------------------------------------
# Tool execution helper
# ---------------------------------------------------------------------------

def _execute_tool(tool_obj: Any, tool_input: Any) -> str:
    """Execute a single tool safely, returning a string result."""
    import json

    args = tool_input
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except Exception:
            args = {}
    elif not isinstance(args, dict):
        args = {}

    try:
        result = tool_obj.invoke(args)
        if isinstance(result, str):
            return result
        return str(result)
    except Exception as exc:
        logger.warning(
            "Tool '%s' raised during execution: %s",
            getattr(tool_obj, "name", "unknown"),
            str(exc)[:200],
        )
        return f"[Tool error: {type(exc).__name__} — {str(exc)[:100]}]"


# ---------------------------------------------------------------------------
# Main agent entrypoint
# ---------------------------------------------------------------------------

def run_with_tools(
    question: str,
    cfg,  # LangChainConfig
    tools: Optional[List[Any]] = None,
    history: Optional[List[Dict[str, str]]] = None,
) -> Optional[Dict[str, Any]]:
    """
    Run the LangChain tool-calling agent for a user question with retry and provider fallback.

    Parameters
    ----------
    question : str
        The user query.
    cfg : LangChainConfig
        LangChain configuration.
    tools : list, optional
        Custom list of LangChain tools. If omitted or None, defaults to ALL_CRICKET_TOOLS.
    history : list, optional
        Prior conversation turns as [{"role": "user"|"assistant", "content": str}, ...].

    Returns
    -------
    dict | None
        On success: {"answer": str, "provider": str, "tools_called": list, "iterations": int}
        On failure / disabled: None  (caller should fall through to legacy pipeline)
    """
    if tools is not None and not getattr(cfg, "enabled", False):
        from dataclasses import replace
        cfg = replace(cfg, enabled=True)

    if not cfg.enabled:
        return None

    if not question or not question.strip():
        return None

    start_time = time.monotonic()

    try:
        SystemMessage, HumanMessage, AIMessage, ToolMessage = _lc_imports()
    except ImportError as exc:
        logger.warning("LangChain not available: %s", exc)
        return None

    # Import tool list and orchestrator
    try:
        from app.ai.tools.cricket_tools import ALL_CRICKET_TOOLS
        from app.ai.llm.langchain_orchestrator import (
            build_tool_calling_chain,
            _invoke_with_retry_response,
            _build_llm,
        )
    except ImportError as exc:
        logger.warning("LangChain agent imports failed: %s", exc)
        return None

    active_tools = tools if tools is not None else ALL_CRICKET_TOOLS

    if tools is not None:
        system_content = (
            "You are CricketGPT with connected GitHub integration capabilities.\n"
            "When answering questions about the user's GitHub repositories, files, code, or commits:\n"
            "1. You have real, read-only GitHub MCP tools to inspect repositories, file contents, directories, commits, issues, and PRs.\n"
            "2. Direct Inspection: When repository names or owner/repo paths are already provided in the prompt (e.g. `Baasith04/money-manager-frontend` and `Baasith04/money-manager-backend`), DO NOT search for them. Immediately call `github_get_file_contents` to inspect directory structures and read source files.\n"
            "3. Source Code & API Inspection: Prioritize inspecting the actual operational source files. For backend repos, always inspect the main server entry point (`Backend/server.js`, `server.js`, `app.js`, `index.js`) and database models (`models/Transaction.js`), never `.env` or lockfiles. For frontend repos, inspect the main component making API requests (`frontend/src/App.jsx`).\n"
            "4. Dual Repositories & Parallel Reads: When asked to compare two repositories, retrieve and inspect key files from BOTH repositories to compare API endpoints, HTTP methods, request payloads, response structures, and detect integration mismatches. You may issue multiple `github_get_file_contents` tool calls in parallel in a single turn to read multiple files or directories simultaneously.\n"
            "5. Factual Grounded Synthesis: Ground your final answer strictly in the retrieved code, citing exact file paths and names as evidence.\n"
            "6. Never claim you cannot pull or inspect source code; you have real GitHub MCP tools. Never fabricate details. Never output access tokens or secrets."
        )
    else:
        system_content = (
            "You are CricketGPT, an expert AI assistant specializing in the Indian Premier League (IPL).\n"
            "Use the provided cricket tools to fetch statistics, player data, match info, and records.\n"
            "Synthesize your final answer clearly based on the retrieved tool data."
        )

    # Get all tool-capable LLMs in configured fallback order
    tool_chain = build_tool_calling_chain(active_tools, cfg)
    if not tool_chain:
        logger.info("LangChain: no tool-calling provider available; falling through.")
        return None

    tool_map: Dict[str, Any] = {t.name: t for t in active_tools}

    # Attempt with primary, then fall back to next provider if needed
    for provider_name, llm_with_tools in tool_chain:
        messages: List[Any] = []
        if tools is not None:
            messages.append(SystemMessage(content=system_content))

        # Add prior conversation history if provided
        if history:
            recent_turns = [
                h for h in history[-6:]
                if isinstance(h, dict) and h.get("content") and h.get("content").strip() != question.strip()
            ]
            for h in recent_turns:
                role = h.get("role", "")
                text = h.get("content", "")
                if role == "user":
                    messages.append(HumanMessage(content=text))
                elif role == "assistant":
                    truncated_text = text[:600] + ("..." if len(text) > 600 else "")
                    messages.append(AIMessage(content=truncated_text))

        messages.append(HumanMessage(content=question))
        tools_called: List[str] = []
        iterations = 0
        provider_failed = False

        while iterations < cfg.max_tool_iterations:
            iterations += 1

            try:
                response = _invoke_with_retry_response(
                    llm=llm_with_tools,
                    messages=messages,
                    provider=provider_name,
                    max_retries=cfg.max_retries,
                    min_wait=cfg.retry_min_seconds,
                    max_wait=cfg.retry_max_seconds,
                )
            except Exception as exc:
                logger.warning(
                    "LangChain agent: provider %s failed on iteration %d: %s",
                    provider_name,
                    iterations,
                    str(exc)[:120],
                )
                provider_failed = True
                break

            messages.append(response)

            # Check for tool calls in the response
            tool_calls = getattr(response, "tool_calls", None) or []
            if not tool_calls:
                # Model returned a plain-text answer
                content = getattr(response, "content", None) or str(response)
                if not content or not content.strip():
                    logger.warning("LangChain agent: empty final response from %s.", provider_name)
                    provider_failed = True
                    break

                elapsed = time.monotonic() - start_time
                logger.info(
                    "LangChain agent: completed in %.2fs via %s, %d iteration(s), tools=%s.",
                    elapsed,
                    provider_name,
                    iterations,
                    tools_called,
                )
                return {
                    "answer": content.strip(),
                    "provider": provider_name,
                    "tools_called": tools_called,
                    "iterations": iterations,
                    "elapsed_seconds": round(elapsed, 2),
                }

            # Execute each requested tool and add results to message history
            for tc in tool_calls:
                tool_name = tc.get("name") or tc.get("function", {}).get("name", "")
                raw_args = tc.get("args") or tc.get("function", {}).get("arguments", {})
                tool_id = tc.get("id", f"call_{tool_name}_{iterations}")

                tools_called.append(tool_name)
                logger.info("[GitHub MCP] Tool selected by LLM: %s with args: %s", tool_name, raw_args)

                if tool_name not in tool_map:
                    tool_result = f"[Unknown tool '{tool_name}'. Available: {', '.join(tool_map.keys())}]"
                else:
                    tool_result = _execute_tool(tool_map[tool_name], raw_args)

                messages.append(
                    ToolMessage(
                        content=tool_result,
                        tool_call_id=tool_id,
                    )
                )
                time.sleep(1.0)

        if tools is not None and tools_called:
            logger.info(
                "LangChain agent: provider %s finished tool loop with %d tool calls (provider_failed=%s). Performing synthesis pass.",
                provider_name,
                len(tools_called),
                provider_failed,
            )
            if not provider_failed:
                # Synthesis pass: prompt the model to provide its final answer based on accumulated evidence
                logger.info("LangChain agent: synthesizing final answer from %d tool outputs...", len(tools_called))
                messages.append(
                    HumanMessage(
                        content=(
                            "You have gathered sufficient tool output. Based on all the retrieved tool outputs and "
                            "file contents above, provide your final comprehensive, structured answer to the user's question now. "
                            "Do not call any additional tools."
                        )
                    )
                )
                try:
                    final_resp = _invoke_with_retry_response(
                        llm=llm_with_tools,
                        messages=messages,
                        provider=provider_name,
                        max_retries=cfg.max_retries,
                        min_wait=cfg.retry_min_seconds,
                        max_wait=cfg.retry_max_seconds,
                    )
                    final_content = getattr(final_resp, "content", None) or str(final_resp)
                    if final_content and final_content.strip() and not getattr(final_resp, "tool_calls", None):
                        elapsed = time.monotonic() - start_time
                        logger.info(
                            "LangChain agent: prompt synthesis completed in %.2fs via %s.",
                            elapsed,
                            provider_name,
                        )
                        return {
                            "answer": final_content.strip(),
                            "provider": provider_name,
                            "tools_called": tools_called,
                            "iterations": iterations,
                            "elapsed_seconds": round(elapsed, 2),
                        }
                except Exception as syn_exc:
                    logger.warning("LangChain agent: prompt synthesis pass failed: %s", syn_exc)

            # Fallback text synthesis using plain LLM (no tool schema) to guarantee clean markdown without tool calling 400 errors
            try:
                timeout = getattr(cfg, "tool_timeout_seconds", 30)
                base_llm = _build_llm(provider_name, timeout)
                if base_llm:
                    tool_context_lines = []
                    for m in messages:
                        if isinstance(m, ToolMessage):
                            content_snippet = str(m.content)[:3500]
                            tool_context_lines.append(f"[Retrieved Data Snippet]:\n{content_snippet}")
                    combined_context = "\n\n".join(tool_context_lines)
                    prior_context = ""
                    if history:
                        prior_turns = []
                        for h in history[-4:]:
                            r = h.get("role", "")
                            c = (h.get("content", "") or "")[:300].strip()
                            if c and c != question.strip():
                                prior_turns.append(f"{r.capitalize()}: {c}")
                        if prior_turns:
                            prior_context = "Prior Conversation Context:\n" + "\n".join(prior_turns) + "\n\n"

                    synthesis_messages = [
                        SystemMessage(content="You are an expert software engineer analyzing GitHub repositories based on retrieved data. Provide a detailed, factual, structured analysis in markdown."),
                        HumanMessage(content=f"{prior_context}User Question: {question}\n\nRetrieved GitHub Data:\n{combined_context}\n\nPlease synthesize a complete, detailed answer addressing the user's question based strictly on the retrieved data above.")
                    ]
                    syn_res = _invoke_with_retry_response(
                        llm=base_llm,
                        messages=synthesis_messages,
                        provider=provider_name,
                        max_retries=cfg.max_retries + 2,
                        min_wait=cfg.retry_min_seconds,
                        max_wait=15.0,
                    )
                    syn_text = getattr(syn_res, "content", None) or str(syn_res)
                    if syn_text and syn_text.strip():
                        elapsed = time.monotonic() - start_time
                        logger.info(
                            "LangChain agent: fallback text synthesis completed in %.2fs via %s.",
                            elapsed,
                            provider_name,
                        )
                        return {
                            "answer": syn_text.strip(),
                            "provider": provider_name,
                            "tools_called": tools_called,
                            "iterations": iterations,
                            "elapsed_seconds": round(elapsed, 2),
                        }
            except Exception as base_syn_exc:
                logger.warning("LangChain agent: base LLM synthesis failed: %s", base_syn_exc)

        if not cfg.fallback_enabled:
            break

    logger.warning("LangChain agent: all tool-capable providers exhausted. Falling through.")
    return None

