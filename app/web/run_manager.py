"""Runtime run manager with event fan-out and JSON persistence."""

from __future__ import annotations

import json
import logging
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from queue import Queue
from threading import RLock, Thread
from uuid import uuid4

from app.config import Settings
from app.controller import run_agent
from app.web.schemas import (
    CreateRunRequest,
    RunArtifacts,
    RunEvent,
    RunSnapshot,
    RunSummary,
)

logger = logging.getLogger(__name__)


class RunManager:
    def __init__(self, settings: Settings) -> None:
        self._base_settings = settings
        self._runs_dir = settings.output_dir / "runs"
        self._runs_dir.mkdir(parents=True, exist_ok=True)
        self._lock = RLock()
        self._runs: dict[str, RunSnapshot] = {}
        self._subscribers: dict[str, list[Queue[RunEvent]]] = {}
        self._load_persisted_runs()

    def list_runs(self) -> list[RunSummary]:
        with self._lock:
            runs = sorted(
                self._runs.values(),
                key=lambda item: item.summary.created_at,
                reverse=True,
            )
            return [item.summary.model_copy(deep=True) for item in runs]

    def get_run(self, run_id: str) -> RunSnapshot:
        with self._lock:
            snapshot = self._runs.get(run_id)
            if snapshot is None:
                raise KeyError(f"Unknown run_id: {run_id}")
            return snapshot.model_copy(deep=True)

    def get_artifacts(self, run_id: str) -> RunArtifacts:
        return self.get_run(run_id).artifacts

    def create_and_start(self, request: CreateRunRequest) -> RunSummary:
        run_id = uuid4().hex
        now = datetime.now(UTC)
        snapshot = RunSnapshot(
            summary=RunSummary(run_id=run_id, query=request.query, status="queued", created_at=now),
            artifacts=RunArtifacts(),
        )
        with self._lock:
            self._runs[run_id] = snapshot
            self._subscribers[run_id] = []
        self._emit(run_id, "run.queued", {"query": request.query})

        thread = Thread(target=self._execute_run, args=(run_id, request), daemon=True)
        thread.start()
        return self.get_run(run_id).summary

    def subscribe(self, run_id: str) -> Queue[RunEvent]:
        queue: Queue[RunEvent] = Queue()
        with self._lock:
            if run_id not in self._runs:
                raise KeyError(f"Unknown run_id: {run_id}")
            self._subscribers.setdefault(run_id, []).append(queue)
        return queue

    def unsubscribe(self, run_id: str, queue: Queue[RunEvent]) -> None:
        with self._lock:
            subscribers = self._subscribers.get(run_id, [])
            if queue in subscribers:
                subscribers.remove(queue)

    def is_terminal(self, run_id: str) -> bool:
        with self._lock:
            snapshot = self._runs.get(run_id)
            if snapshot is None:
                return True
            return snapshot.summary.status in {"completed", "failed"}

    def replay_events(self, run_id: str) -> list[RunEvent]:
        with self._lock:
            snapshot = self._runs.get(run_id)
            if snapshot is None:
                raise KeyError(f"Unknown run_id: {run_id}")
            return [event.model_copy(deep=True) for event in snapshot.events]

    def _execute_run(self, run_id: str, request: CreateRunRequest) -> None:
        started = datetime.now(UTC)
        with self._lock:
            snapshot = self._runs[run_id]
            snapshot.summary.status = "running"
            snapshot.summary.started_at = started
        self._emit(run_id, "run.started", {"query": request.query})

        settings = replace(self._base_settings)
        if request.max_steps is not None:
            settings.max_steps = request.max_steps
        if request.debug:
            settings.log_level = "DEBUG"

        try:
            state = run_agent(
                request.query,
                settings,
                event_handler=lambda event_type, data: self._emit(run_id, event_type, data),
            )
        except Exception as exc:  # pragma: no cover - runtime safety
            logger.exception("Run failed run_id=%s", run_id)
            with self._lock:
                snapshot = self._runs[run_id]
                snapshot.summary.status = "failed"
                snapshot.summary.ended_at = datetime.now(UTC)
                snapshot.summary.metrics.duration_ms = int(
                    (snapshot.summary.ended_at - started).total_seconds() * 1000
                )
            self._emit(run_id, "run.failed", {"error": str(exc)})
            self._persist_run(run_id)
            return

        ended = datetime.now(UTC)
        with self._lock:
            snapshot = self._runs[run_id]
            snapshot.summary.status = "completed"
            snapshot.summary.ended_at = ended
            snapshot.summary.metrics.step_count = state.step_count
            snapshot.summary.metrics.failure_count = state.consecutive_failures
            snapshot.summary.metrics.duration_ms = int((ended - started).total_seconds() * 1000)
            snapshot.summary.metrics.token_usage = dict(state.token_usage)
            snapshot.artifacts = RunArtifacts(
                final_report=state.final_report,
                sources=[source.model_dump(mode="json") for source in state.sources],
                notes=list(state.notes),
            )
        self._emit(
            run_id,
            "run.completed",
            {"step_count": state.step_count, "sources": len(state.sources)},
        )
        self._persist_run(run_id)

    def _emit(self, run_id: str, event_type: str, data: dict[str, object]) -> None:
        with self._lock:
            snapshot = self._runs.get(run_id)
            if snapshot is None:
                return
            sequence = len(snapshot.events) + 1
            event = RunEvent(
                run_id=run_id,
                sequence=sequence,
                type=event_type,
                timestamp=datetime.now(UTC),
                data=dict(data),
            )
            snapshot.events.append(event)
            subscribers = list(self._subscribers.get(run_id, []))

        for subscriber in subscribers:
            subscriber.put(event)

    def _persist_run(self, run_id: str) -> None:
        snapshot = self.get_run(run_id)
        destination = self._runs_dir / f"{run_id}.json"
        destination.write_text(
            json.dumps(snapshot.model_dump(mode="json"), indent=2),
            encoding="utf-8",
        )

    def _load_persisted_runs(self) -> None:
        for path in self._runs_dir.glob("*.json"):
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
                snapshot = RunSnapshot.model_validate(payload)
            except Exception:
                logger.warning("Skipping invalid persisted run file: %s", path)
                continue
            self._runs[snapshot.summary.run_id] = snapshot
            self._subscribers[snapshot.summary.run_id] = []
