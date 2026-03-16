"""State helpers."""

from __future__ import annotations

from app.models import AgentState


def init_state(user_query: str) -> AgentState:
    """Create initial state for a run."""
    return AgentState(user_query=user_query)
