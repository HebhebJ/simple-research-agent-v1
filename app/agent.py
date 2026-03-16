"""Main agent loop implementation."""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any
from urllib.parse import urlparse

from app.config import Settings
from app.llm.gemini_client import GeminiClient
from app.models import (
    ActionType,
    AgentState,
    Source,
    ToolCall,
    ToolExecutionRecord,
)
from app.prompts import build_decision_prompt
from app.report_writer import build_no_sources_report, build_report
from app.tool_executor import ToolExecutor
from app.tool_registry import build_default_registry

logger = logging.getLogger(__name__)


def run_loop(
    state: AgentState,
    settings: Settings,
    event_handler: Callable[[str, dict[str, Any]], None] | None = None,
) -> AgentState:
    def emit(event_type: str, data: dict[str, Any]) -> None:
        if event_handler is None:
            return
        try:
            event_handler(event_type, data)
        except Exception:  # pragma: no cover - eventing must not break run
            logger.exception("Event handler failed for event=%s", event_type)

    client = GeminiClient(
        settings.llm_api_key,
        settings.llm_model,
        settings.llm_base_url,
        settings.llm_timeout_seconds,
    )
    registry = build_default_registry(
        state=state,
        max_search_results=settings.max_search_results,
        request_timeout_seconds=settings.request_timeout_seconds,
        output_dir=str(settings.output_dir),
    )
    executor = ToolExecutor(registry)
    failure_limit = 3
    stop_reason = "loop_exit_without_finish"

    for _ in range(settings.max_steps):
        state.step_count += 1
        emit(
            "step.started",
            {"step": state.step_count, "max_steps": settings.max_steps},
        )
        prompt = build_decision_prompt(
            state=state,
            max_steps=settings.max_steps,
            max_search_results=settings.max_search_results,
        )
        emit(
            "model.requested",
            {
                "step": state.step_count,
                "provider": settings.llm_provider,
                "model": settings.llm_model,
            },
        )
        try:
            decision, decision_trace = client.decide_next_action_with_trace(prompt)
            usage = decision_trace.get("usage", {})
            prompt_tokens = int(usage.get("prompt_tokens", 0) or 0)
            completion_tokens = int(usage.get("completion_tokens", 0) or 0)
            total_tokens = int(
                usage.get("total_tokens", prompt_tokens + completion_tokens) or 0
            )
            state.token_usage["prompt_tokens"] += prompt_tokens
            state.token_usage["completion_tokens"] += completion_tokens
            state.token_usage["total_tokens"] += total_tokens
            emit(
                "model.responded",
                {
                    "step": state.step_count,
                    "duration_ms": decision_trace.get("duration_ms", 0),
                    "raw_response": decision_trace.get("raw_response", ""),
                    "parsed_decision": decision.model_dump(),
                    "usage": {
                        "prompt_tokens": prompt_tokens,
                        "completion_tokens": completion_tokens,
                        "total_tokens": total_tokens,
                    },
                    "fallback": bool(decision_trace.get("fallback", False)),
                },
            )
        except Exception as exc:  # pragma: no cover - defensive runtime guard
            state.consecutive_failures += 1
            message = f"Decision step failed at step {state.step_count}: {exc}"
            state.notes.append(message)
            state.observations.append(message)
            emit(
                "model.error",
                {
                    "step": state.step_count,
                    "error": str(exc),
                    "consecutive_failures": state.consecutive_failures,
                },
            )
            logger.exception("Decision step failed at step %s", state.step_count)
            if state.consecutive_failures >= failure_limit:
                logger.warning("Stopping due to repeated decision failures.")
                stop_reason = "decision_failures"
                break
            continue

        logger.info("Step %s decision action=%s", state.step_count, decision.action.value)
        if decision.reason:
            state.notes.append(decision.reason)
        emit(
            "decision.made",
            {
                "step": state.step_count,
                "action": decision.action.value,
                "reason": decision.reason,
                "tool_name": decision.tool_name,
            },
        )

        forced_call: ToolCall | None = None
        if decision.action == ActionType.FINISH:
            if state.step_count < settings.max_steps and not _has_minimum_evidence(state):
                blocked_reason = (
                    "Finish blocked: insufficient high-confidence evidence. "
                    "Need at least 2 high-quality sources from distinct domains."
                )
                state.notes.append(blocked_reason)
                state.observations.append(blocked_reason)
                emit(
                    "run.finish_blocked",
                    {
                        "step": state.step_count,
                        "high_confidence_count": len(state.high_confidence_urls),
                        "distinct_high_confidence_domains": _count_distinct_domains(
                            state.high_confidence_urls
                        ),
                    },
                )
                forced_call = ToolCall(
                    name="search_web",
                    args={
                        "query": f"{state.user_query} official documentation github",
                        "max_results": settings.max_search_results,
                    },
                )
            else:
                logger.info("Agent finished at step %s", state.step_count)
                if not state.sources:
                    state.final_report = build_no_sources_report(
                        state.user_query,
                        state.observations,
                        settings.max_steps,
                    )
                    state.notes.append(
                        "Finish action overridden with deterministic no-sources fallback report."
                    )
                else:
                    state.final_report = decision.final_answer
                emit(
                    "run.finish_requested",
                    {
                        "step": state.step_count,
                        "has_sources": len(state.sources) > 0,
                        "final_report_length": len(state.final_report or ""),
                    },
                )
                return state

        call = forced_call or ToolCall(name=decision.tool_name or "", args=decision.tool_args or {})
        if call.name == "read_url":
            candidate = _normalize_url(str(call.args.get("url", "")))
            if candidate and candidate in state.read_urls:
                skip_message = f"Skipped duplicate read_url call for {candidate}"
                state.notes.append(skip_message)
                state.observations.append(skip_message)
                emit(
                    "tool.skipped",
                    {
                        "step": state.step_count,
                        "tool_name": "read_url",
                        "reason": "duplicate_url",
                        "url": candidate,
                    },
                )
                emit(
                    "state.updated",
                    {
                        "step": state.step_count,
                        "observation_count": len(state.observations),
                        "source_count": len(state.sources),
                        "failure_count": state.consecutive_failures,
                        "token_usage": state.token_usage,
                        "high_confidence_count": len(state.high_confidence_urls),
                        "low_quality_count": len(state.low_quality_urls),
                    },
                )
                continue

        logger.info("Executing tool: %s", call.name)
        emit(
            "tool.started",
            {
                "step": state.step_count,
                "tool_name": call.name,
                "tool_args": call.args,
            },
        )
        result = executor.execute(call)
        state.tool_history.append(
            ToolExecutionRecord(step=state.step_count, call=call, result=result)
        )
        _apply_tool_result_to_state(state, result)
        logger.info(
            "Tool %s completed success=%s", result.tool_name, result.success
        )
        emit(
            "tool.completed",
            {
                "step": state.step_count,
                "tool_name": result.tool_name,
                "success": result.success,
                "error": result.error,
                "result": result.content,
            },
        )
        if result.success:
            state.consecutive_failures = 0
        else:
            state.consecutive_failures += 1
            if state.consecutive_failures >= failure_limit:
                state.notes.append("Stopping due to repeated tool failures.")
                logger.warning("Stopping due to repeated tool failures.")
                stop_reason = "tool_failures"
                break
        emit(
            "state.updated",
            {
                "step": state.step_count,
                "observation_count": len(state.observations),
                "source_count": len(state.sources),
                "failure_count": state.consecutive_failures,
                "token_usage": state.token_usage,
                "high_confidence_count": len(state.high_confidence_urls),
                "low_quality_count": len(state.low_quality_urls),
            },
        )

    if state.step_count >= settings.max_steps:
        stop_reason = "max_steps_reached"
    state.notes.append("Loop exited without finish action.")
    logger.warning("Loop exited without finish action. reason=%s", stop_reason)
    state.final_report = build_report(state.user_query, state.observations, state.sources)
    event_name = "run.max_steps_reached" if stop_reason == "max_steps_reached" else "run.terminated"
    emit(
        event_name,
        {
            "steps": state.step_count,
            "reason": stop_reason,
            "final_report_length": len(state.final_report or ""),
        },
    )
    return state


def _apply_tool_result_to_state(state: AgentState, result: object) -> None:
    # Import avoided at module top to keep signature simple and typed above.
    from app.models import ToolResult

    if not isinstance(result, ToolResult):
        state.observations.append("Invalid tool result object received.")
        return

    if not result.success:
        state.observations.append(
            f"Tool {result.tool_name} failed: {result.error or 'unknown error'}"
        )
        return

    summary = _summarize_tool_content(result.tool_name, result.content)
    state.observations.append(summary)

    if result.tool_name == "search_web":
        raw_results = result.content.get("results", [])
        if isinstance(raw_results, list):
            for item in raw_results:
                if not isinstance(item, dict):
                    continue
                _add_source_if_new(
                    state,
                    title=str(item.get("title", "Untitled")),
                    url=str(item.get("url", "")),
                    snippet=str(item.get("snippet", "")),
                )

    if result.tool_name == "read_url":
        read_url = _normalize_url(str(result.content.get("url", "")))
        if read_url and read_url not in state.read_urls:
            state.read_urls.append(read_url)
        quality = _assess_read_quality(result.content)
        quality_note = (
            f"read_url quality={quality['quality']} score={quality['score']} "
            f"for {read_url or 'unknown url'}"
        )
        state.notes.append(quality_note)
        if quality["quality"] == "high":
            if read_url and read_url not in state.high_confidence_urls:
                state.high_confidence_urls.append(read_url)
        else:
            if read_url and read_url not in state.low_quality_urls:
                state.low_quality_urls.append(read_url)
            state.observations.append(
                f"Low-signal page detected at {read_url or 'unknown url'}: "
                + "; ".join(quality["reasons"])
            )
        _add_source_if_new(
            state,
            title=str(result.content.get("title", "Untitled")),
            url=str(result.content.get("url", "")),
            snippet=None,
        )


def _add_source_if_new(
    state: AgentState,
    title: str,
    url: str,
    snippet: str | None,
) -> None:
    if not url.startswith("http://") and not url.startswith("https://"):
        return
    if any(str(source.url) == url for source in state.sources):
        return
    state.sources.append(Source(title=title or "Untitled", url=url, snippet=snippet))


def _summarize_tool_content(tool_name: str, content: dict[str, object]) -> str:
    if tool_name == "search_web":
        results = content.get("results", [])
        count = len(results) if isinstance(results, list) else 0
        return f"search_web returned {count} results."
    if tool_name == "read_url":
        title = str(content.get("title", "Untitled"))
        text = str(content.get("text", ""))
        excerpt = text[:220]
        return f"read_url parsed '{title}'. Excerpt: {excerpt}"
    if tool_name == "list_sources":
        count = content.get("count", 0)
        return f"list_sources shows {count} sources currently."
    if tool_name == "save_report":
        path = str(content.get("saved_path", ""))
        return f"save_report wrote file: {path}"
    return f"{tool_name} succeeded."


def _normalize_url(value: str) -> str:
    return value.strip()


def _count_distinct_domains(urls: list[str]) -> int:
    domains = {urlparse(url).hostname for url in urls if urlparse(url).hostname}
    return len(domains)


def _has_minimum_evidence(state: AgentState) -> bool:
    if len(state.high_confidence_urls) < 2:
        return False
    return _count_distinct_domains(state.high_confidence_urls) >= 2


def _assess_read_quality(content: dict[str, object]) -> dict[str, object]:
    text = str(content.get("text", "") or "")
    title = str(content.get("title", "") or "")
    reasons: list[str] = []
    score = 100

    if len(text) < 700:
        score -= 35
        reasons.append("content_too_short")

    low_signal_terms = (
        "manage cookie consent",
        "accept our cookies",
        "register for the webinar",
        "limited seats available",
        "view preferences",
    )
    hits = sum(1 for term in low_signal_terms if term in text.lower())
    if hits >= 2:
        score -= min(45, hits * 12)
        reasons.append("cookie_or_marketing_noise")

    if text.count(" - ") > 40:
        score -= 15
        reasons.append("list_or_navigation_heavy")

    if title.lower().startswith("404") or "not found" in title.lower():
        score -= 50
        reasons.append("not_found_page")

    quality = "high" if score >= 60 else "low"
    return {"quality": quality, "score": max(0, score), "reasons": reasons}
