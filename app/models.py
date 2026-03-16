"""Pydantic models for decisions, tools, and runtime state."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, model_validator


class ActionType(str, Enum):
    TOOL = "tool"
    FINISH = "finish"


class Source(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1)
    url: HttpUrl
    snippet: str | None = None


class SearchResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1)
    url: HttpUrl
    snippet: str = ""


class ReadUrlResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    url: HttpUrl
    title: str
    text: str
    truncated: bool = False


class SaveReportArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    filename: str = Field(min_length=1, max_length=120)
    content: str = Field(min_length=1)


class ToolDefinition(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    description: str
    parameters_schema: dict[str, Any] = Field(default_factory=dict)


class ToolCall(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    args: dict[str, Any] = Field(default_factory=dict)


class ToolResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tool_name: str
    success: bool
    content: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None


class AgentDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: ActionType
    tool_name: str | None = None
    tool_args: dict[str, Any] | None = None
    reason: str = Field(default="", max_length=500)
    final_answer: str | None = Field(default=None, max_length=200000)

    @model_validator(mode="after")
    def validate_action_fields(self) -> "AgentDecision":
        if self.action == ActionType.TOOL:
            if not self.tool_name:
                raise ValueError("tool_name is required when action=tool")
            if self.tool_args is None:
                self.tool_args = {}
            if self.final_answer is not None:
                raise ValueError("final_answer must be null when action=tool")
        if self.action == ActionType.FINISH:
            if self.final_answer is None or not self.final_answer.strip():
                raise ValueError("final_answer is required when action=finish")
            if self.tool_name is not None or self.tool_args is not None:
                raise ValueError("tool_name/tool_args must be null when action=finish")
        return self


class ToolExecutionRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    step: int = Field(ge=0)
    call: ToolCall
    result: ToolResult


class AgentState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_query: str = Field(min_length=1)
    step_count: int = Field(default=0, ge=0)
    observations: list[str] = Field(default_factory=list)
    sources: list[Source] = Field(default_factory=list)
    tool_history: list[ToolExecutionRecord] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
    final_report: str | None = None
    consecutive_failures: int = Field(default=0, ge=0)
    token_usage: dict[str, int] = Field(
        default_factory=lambda: {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
    )
    read_urls: list[str] = Field(default_factory=list)
    high_confidence_urls: list[str] = Field(default_factory=list)
    low_quality_urls: list[str] = Field(default_factory=list)
