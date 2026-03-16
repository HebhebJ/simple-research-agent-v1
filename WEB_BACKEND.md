# Web Backend Documentation

## Purpose
The web backend exposes the research agent as an HTTP API with live event streaming (SSE) and persisted run history.

## Location
- `app/web/server.py`: FastAPI app, routes, SSE endpoint, static frontend mount.
- `app/web/run_manager.py`: Run lifecycle, background execution, in-memory state, JSON persistence, subscriber fan-out.
- `app/web/schemas.py`: Pydantic contracts for web request/response/event payloads.
- `app/web/main.py`: Local launcher (`uvicorn`).

## How It Works
1. Client calls `POST /api/runs` with query/options.
2. Backend creates a run (`queued`), starts a background thread, emits `run.started`.
3. Agent loop runs via `run_agent(...)` and emits structured events (`model.*`, `decision.made`, `tool.*`, `state.updated`).
4. Events are:
- appended to run timeline in memory,
- pushed to active SSE subscribers,
- persisted at completion/failure to `outputs/runs/<run_id>.json`.
5. Client can fetch snapshots/history or stream live updates.

## API Endpoints
- `GET /api/health`
  - Returns: `{"status":"ok"}`

- `POST /api/runs`
  - Request body:
    - `query: string` (required)
    - `max_steps: int` (optional)
    - `debug: bool` (optional)
  - Returns run summary in `{"run": ...}`.

- `GET /api/runs`
  - Returns recent runs: `{"runs":[...]}`

- `GET /api/runs/{run_id}`
  - Returns full snapshot:
    - `summary`
    - `events`
    - `artifacts`

- `GET /api/runs/{run_id}/artifacts`
  - Returns:
    - `final_report`
    - `sources`
    - `notes`

- `GET /api/runs/{run_id}/events` (SSE)
  - Streams:
    - replay of existing run events first,
    - then live events,
    - keepalive comments while waiting.
  - Message format:
    - `id: <sequence>`
    - `data: <json RunEvent>`

## Event Model
Each event contains:
- `run_id`
- `sequence` (monotonic per run)
- `type` (string)
- `timestamp` (UTC ISO datetime)
- `data` (event-specific object)

Common event types:
- `run.queued`, `run.started`, `run.completed`, `run.failed`
- `step.started`
- `model.requested`, `model.responded`, `model.error`
- `decision.made`
- `tool.started`, `tool.completed`
- `tool.skipped` (for deduped tool requests such as duplicate `read_url`)
- `state.updated`
- `run.finish_requested`, `run.finish_blocked`, `run.max_steps_reached`, `run.terminated`

## Observability Payloads
- `model.responded` includes:
  - raw model response text,
  - parsed decision JSON,
  - call duration,
  - usage tokens (if provider returns usage).
- `tool.completed` includes:
  - tool name,
  - success/failure,
  - normalized error,
  - result payload.
  - for `search_web`, result payload includes provider attempts (`providers_attempted`) and blocked-provider diagnostics when relevant.
- `state.updated` includes:
  - observation/source counts,
  - failure count,
  - cumulative token usage.

## Persistence
- Directory: `outputs/runs/`
- File: `outputs/runs/<run_id>.json`
- Contents: full `RunSnapshot` (`summary`, `events`, `artifacts`).
- Persisted runs are loaded at startup for history/replay.

## Run Status
Allowed statuses:
- `queued`
- `running`
- `completed`
- `failed`

## Static Frontend Serving
If `web/dist/` exists, backend mounts it at `/` using `StaticFiles` in `server.py`.

## Local Run
1. Install project dependencies: `pip install -e .`
2. Configure `.env` (`MOONSHOT_API_KEY`, etc.)
3. Start backend:
```bash
python -m app.web.main
```
4. API base URL: `http://127.0.0.1:8000`

## Notes and Safety
- API keys are never emitted in event payloads.
- Runs execute in background daemon threads.
- SSE uses replay + live fan-out so reconnecting clients can recover context.
