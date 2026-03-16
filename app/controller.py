"""Controller entrypoint for coordinating the agent loop."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from app.agent import run_loop
from app.config import Settings
from app.models import AgentState
from app.state import init_state


def run_agent(
    user_query: str,
    settings: Settings,
    event_handler: Callable[[str, dict[str, Any]], None] | None = None,
) -> AgentState:
    """Run the main controller flow."""
    state = init_state(user_query)
    state.notes.append(
        f"Controller initialized provider={settings.llm_provider}, model={settings.llm_model}."
    )
    return run_loop(state, settings, event_handler=event_handler)
