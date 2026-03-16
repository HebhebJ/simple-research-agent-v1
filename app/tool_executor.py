"""Safe tool execution wrapper."""

from __future__ import annotations

import logging
from typing import Any

from app.models import ToolCall, ToolResult
from app.tool_registry import ToolRegistry


logger = logging.getLogger(__name__)


class ToolExecutor:
    def __init__(self, registry: ToolRegistry) -> None:
        self.registry = registry

    def execute(self, call: ToolCall) -> ToolResult:
        if not isinstance(call.args, dict):
            return ToolResult(
                tool_name=call.name,
                success=False,
                error="Tool args must be an object.",
                content={},
            )

        try:
            spec = self.registry.get(call.name)
        except KeyError as exc:
            return ToolResult(
                tool_name=call.name,
                success=False,
                error=str(exc),
                content={},
            )

        if spec.param_keys:
            invalid = [k for k in call.args.keys() if k not in spec.param_keys]
            if invalid:
                return ToolResult(
                    tool_name=call.name,
                    success=False,
                    error=f"Invalid args for {call.name}: {invalid}",
                    content={},
                )
        missing = [k for k in spec.required_keys if k not in call.args]
        if missing:
            return ToolResult(
                tool_name=call.name,
                success=False,
                error=f"Missing required args for {call.name}: {missing}",
                content={},
            )

        if len(call.args) > 20:
            return ToolResult(
                tool_name=call.name,
                success=False,
                error="Too many tool arguments.",
                content={},
            )

        for key, value in call.args.items():
            if isinstance(value, str) and len(value) > 10000:
                return ToolResult(
                    tool_name=call.name,
                    success=False,
                    error=f"Argument '{key}' is too long.",
                    content={},
                )

        try:
            result: dict[str, Any] = spec.handler(**call.args)
            if call.name == "search_web":
                raw_results = result.get("results", [])
                if not isinstance(raw_results, list) or len(raw_results) == 0:
                    error_message = str(result.get("error", "No search results found."))
                    return ToolResult(
                        tool_name=call.name,
                        success=False,
                        error=error_message,
                        content=result,
                    )
            if call.name == "read_url":
                if result.get("accessible") is False:
                    status = result.get("http_status", "unknown")
                    reason = result.get("blocked_reason", "http_error")
                    return ToolResult(
                        tool_name=call.name,
                        success=False,
                        error=f"Source inaccessible ({status}): {reason}",
                        content=result,
                    )
            return ToolResult(tool_name=call.name, success=True, content=result)
        except Exception as exc:  # pragma: no cover - defensive runtime guard
            logger.exception("Tool %s failed", call.name)
            return ToolResult(
                tool_name=call.name,
                success=False,
                error=str(exc),
                content={},
            )
