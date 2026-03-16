"""LLM wrapper with structured decision parsing."""

from __future__ import annotations

import json
import logging
from time import perf_counter
from typing import Any

import requests

try:
    from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential
except ImportError:  # pragma: no cover - environment dependent
    def retry(*args, **kwargs):  # type: ignore[no-redef]
        del args, kwargs

        def decorator(func):
            return func

        return decorator

    def retry_if_exception_type(*args, **kwargs):  # type: ignore[no-redef]
        del args, kwargs
        return None

    def stop_after_attempt(*args, **kwargs):  # type: ignore[no-redef]
        del args, kwargs
        return None

    def wait_exponential(*args, **kwargs):  # type: ignore[no-redef]
        del args, kwargs
        return None

from app.models import ActionType, AgentDecision
from app.prompts import SYSTEM_PROMPT

logger = logging.getLogger(__name__)


def _extract_json_block(text: str) -> str:
    payload = text.strip()
    if payload.startswith("```"):
        lines = payload.splitlines()
        if len(lines) >= 3:
            payload = "\n".join(lines[1:-1]).strip()

    start = payload.find("{")
    end = payload.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("Model response did not contain a JSON object.")
    return payload[start : end + 1]


def _normalize_decision_payload(payload: dict[str, Any]) -> dict[str, Any]:
    normalized = dict(payload)
    reason = normalized.get("reason")
    if isinstance(reason, str) and len(reason) > 500:
        normalized["reason"] = reason[:500]
    return normalized


class GeminiClient:
    def __init__(self, api_key: str, model: str, base_url: str, timeout_seconds: int) -> None:
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    def decide_next_action(self, user_prompt: str) -> AgentDecision:
        decision, _trace = self.decide_next_action_with_trace(user_prompt)
        return decision

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        retry=retry_if_exception_type((ValueError, RuntimeError)),
        reraise=True,
    )
    def decide_next_action_with_trace(
        self, user_prompt: str
    ) -> tuple[AgentDecision, dict[str, Any]]:
        started = perf_counter()
        if self.api_key.lower().startswith(("dummy", "test", "changeme")):
            decision = self._fallback_decision("LLM API key is placeholder; skipping live call.")
            return decision, {
                "raw_response": "",
                "parsed_json": decision.model_dump(),
                "usage": {},
                "duration_ms": int((perf_counter() - started) * 1000),
                "fallback": True,
            }

        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": user_prompt},
                    ],
                    "temperature": 1,
                    "top_p": 0.95,
                },
                timeout=self.timeout_seconds,
            )
            if response.status_code >= 400:
                body = response.text.strip()
                raise requests.HTTPError(
                    f"{response.status_code} {response.reason}: {body[:1200]}",
                    response=response,
                )
        except requests.Timeout as exc:
            raise RuntimeError(f"LLM read timeout after {self.timeout_seconds}s: {exc}") from exc
        except requests.RequestException as exc:  # pragma: no cover - network/provider error
            logger.warning("LLM call failed, using fallback: %s", exc)
            decision = self._fallback_decision(f"LLM call failed: {exc}")
            return decision, {
                "raw_response": "",
                "parsed_json": decision.model_dump(),
                "usage": {},
                "duration_ms": int((perf_counter() - started) * 1000),
                "fallback": True,
            }

        response_payload: dict[str, Any] = response.json()
        raw_text = (
            response_payload.get("choices", [{}])[0]
            .get("message", {})
            .get("content", "")
            .strip()
        )
        if not raw_text:
            raise RuntimeError("LLM returned empty response text.")

        json_text = _extract_json_block(raw_text)
        try:
            decision_payload = json.loads(json_text)
        except json.JSONDecodeError as exc:
            raise ValueError("LLM returned invalid JSON decision.") from exc
        decision_payload = _normalize_decision_payload(decision_payload)
        decision = AgentDecision.model_validate(decision_payload)
        trace = {
            "raw_response": raw_text,
            "parsed_json": decision_payload,
            "usage": response_payload.get("usage", {}),
            "duration_ms": int((perf_counter() - started) * 1000),
            "fallback": False,
        }
        return decision, trace

    def _fallback_decision(self, reason: str) -> AgentDecision:
        return AgentDecision(
            action=ActionType.FINISH,
            reason=reason[:500],
            final_answer=(
                "# Research Report\n\n"
                "## Summary\n"
                "LLM decision step could not run in this environment.\n\n"
                "## Findings\n"
                "- No model-generated findings yet.\n\n"
                "## Sources\n"
                "- No sources collected."
            ),
        )
