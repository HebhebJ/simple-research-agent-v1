"""Web API contracts for run lifecycle and event streaming."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


RunStatus = Literal["queued", "running", "completed", "failed"]


class CreateRunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(min_length=1, max_length=2000)
    max_steps: int | None = Field(default=None, ge=1, le=30)
    debug: bool = False


class RunMetrics(BaseModel):
    model_config = ConfigDict(extra="forbid")

    step_count: int = 0
    duration_ms: int = 0
    failure_count: int = 0
    token_usage: dict[str, int] = Field(
        default_factory=lambda: {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
    )


class RunSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    run_id: str
    query: str
    status: RunStatus
    created_at: datetime
    started_at: datetime | None = None
    ended_at: datetime | None = None
    metrics: RunMetrics = Field(default_factory=RunMetrics)


class RunEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    run_id: str
    sequence: int = Field(ge=1)
    type: str
    timestamp: datetime
    data: dict[str, Any] = Field(default_factory=dict)


class RunArtifacts(BaseModel):
    model_config = ConfigDict(extra="forbid")

    final_report: str | None = None
    sources: list[dict[str, Any]] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class RunSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: RunSummary
    events: list[RunEvent] = Field(default_factory=list)
    artifacts: RunArtifacts = Field(default_factory=RunArtifacts)

