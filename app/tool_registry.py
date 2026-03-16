"""Tool registry for agent-callable tools."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from app.models import AgentState
from app.tools.list_sources import list_sources
from app.tools.read_url import read_url
from app.tools.save_report import save_report
from app.tools.search_web import search_web

@dataclass(frozen=True, slots=True)
class ToolSpec:
    name: str
    description: str
    param_keys: tuple[str, ...]
    required_keys: tuple[str, ...]
    handler: Callable[..., dict[str, Any]]


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolSpec] = {}

    def register(self, spec: ToolSpec) -> None:
        if spec.name in self._tools:
            raise ValueError(f"Tool already registered: {spec.name}")
        self._tools[spec.name] = spec

    def get(self, name: str) -> ToolSpec:
        try:
            return self._tools[name]
        except KeyError as exc:
            raise KeyError(f"Unknown tool: {name}") from exc

    def list_names(self) -> list[str]:
        return sorted(self._tools.keys())


def build_default_registry(
    state: AgentState,
    max_search_results: int,
    request_timeout_seconds: int,
    output_dir: str,
) -> ToolRegistry:
    def _int_arg(value: Any, default: int, *, minimum: int, maximum: int) -> int:
        if value is None:
            return default
        converted = int(value)
        if converted < minimum or converted > maximum:
            raise ValueError(f"Integer arg out of range: [{minimum}, {maximum}]")
        return converted

    def _string_arg(value: Any, *, max_len: int = 2000) -> str:
        converted = str(value).strip()
        if not converted:
            raise ValueError("Required string arg is empty.")
        if len(converted) > max_len:
            raise ValueError("String arg too long.")
        return converted

    registry = ToolRegistry()
    registry.register(
        ToolSpec(
            name="search_web",
            description="Search the web for relevant pages.",
            param_keys=("query", "max_results"),
            required_keys=("query",),
            handler=lambda **kwargs: search_web(
                query=_string_arg(kwargs.get("query", ""), max_len=500),
                max_results=min(
                    _int_arg(
                        kwargs.get("max_results"),
                        max_search_results,
                        minimum=1,
                        maximum=10,
                    ),
                    max_search_results,
                ),
            ),
        )
    )
    registry.register(
        ToolSpec(
            name="read_url",
            description="Read and extract clean text from a URL.",
            param_keys=("url", "timeout_seconds", "max_chars"),
            required_keys=("url",),
            handler=lambda **kwargs: read_url(
                url=_string_arg(kwargs.get("url", ""), max_len=2000),
                timeout_seconds=_int_arg(
                    kwargs.get("timeout_seconds"),
                    request_timeout_seconds,
                    minimum=1,
                    maximum=60,
                ),
                max_chars=_int_arg(kwargs.get("max_chars"), 8000, minimum=500, maximum=50000),
            ),
        )
    )
    registry.register(
        ToolSpec(
            name="list_sources",
            description="List currently collected sources.",
            param_keys=tuple(),
            required_keys=tuple(),
            handler=lambda **_: list_sources(sources=state.sources),
        )
    )
    registry.register(
        ToolSpec(
            name="save_report",
            description="Save report markdown to outputs.",
            param_keys=("filename", "content"),
            required_keys=("filename", "content"),
            handler=lambda **kwargs: save_report(
                filename=_string_arg(kwargs.get("filename", "report.md"), max_len=200),
                content=_string_arg(kwargs.get("content", ""), max_len=200000),
                output_dir=output_dir,
            ),
        )
    )
    return registry
