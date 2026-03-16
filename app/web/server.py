"""FastAPI web backend for research runs and live event streaming."""

from __future__ import annotations

import json
from pathlib import Path
from queue import Empty

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles

from app.config import load_settings
from app.web.run_manager import RunManager
from app.web.schemas import CreateRunRequest, RunEvent


def _encode_sse(event: RunEvent) -> str:
    payload = json.dumps(event.model_dump(mode="json"), ensure_ascii=True)
    return f"id: {event.sequence}\ndata: {payload}\n\n"


def create_app() -> FastAPI:
    settings = load_settings()
    manager = RunManager(settings)
    app = FastAPI(title="Research Agent Web API", version="0.1.0")
    app.state.run_manager = manager

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/api/runs")
    def create_run(request: CreateRunRequest) -> dict[str, object]:
        summary = manager.create_and_start(request)
        return {"run": summary.model_dump(mode="json")}

    @app.get("/api/runs")
    def list_runs() -> dict[str, object]:
        runs = [summary.model_dump(mode="json") for summary in manager.list_runs()]
        return {"runs": runs}

    @app.get("/api/runs/{run_id}")
    def get_run(run_id: str) -> dict[str, object]:
        try:
            snapshot = manager.get_run(run_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return snapshot.model_dump(mode="json")

    @app.get("/api/runs/{run_id}/artifacts")
    def get_artifacts(run_id: str) -> dict[str, object]:
        try:
            artifacts = manager.get_artifacts(run_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return artifacts.model_dump(mode="json")

    @app.get("/api/runs/{run_id}/events")
    def stream_events(run_id: str) -> StreamingResponse:
        try:
            replay = manager.replay_events(run_id)
            queue = manager.subscribe(run_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

        def event_generator():
            try:
                for item in replay:
                    yield _encode_sse(item)
                while True:
                    try:
                        event = queue.get(timeout=10)
                        yield _encode_sse(event)
                    except Empty:
                        if manager.is_terminal(run_id):
                            break
                        yield ": keepalive\n\n"
            finally:
                manager.unsubscribe(run_id, queue)

        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
        )

    web_dist = Path(__file__).resolve().parents[2] / "web" / "dist"
    if web_dist.exists():
        app.mount("/", StaticFiles(directory=str(web_dist), html=True), name="web")

    return app


app = create_app()
