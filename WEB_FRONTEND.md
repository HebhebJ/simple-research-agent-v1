# Web Frontend Documentation

## Purpose
The frontend provides a research console for creating runs, watching live execution, and reviewing final outputs/history.

## Location
- `web/src/App.jsx`: Main orchestration logic, data fetching, SSE subscription, state composition.
- `web/src/components/`: Reusable UI sections (`layout`, `composer`, `history`, `timeline`, `inspectors`, `report`, `ui`).
- `web/src/lib/formatters.js`: Shared display/summary/status helpers.
- `web/src/styles.css`: Design tokens, palette, typography, spacing, responsive rules.
- `web/src/main.jsx`: React entrypoint.
- `web/vite.config.js`: Dev server config and `/api` proxy to backend.
- `web/package.json`: Frontend scripts and dependencies.
- `web/UI_UX_PLAN.md`: UI/UX design strategy, palette, component architecture, and next-iteration goals.

## Main Features
- Run composer:
  - query input,
  - max steps override,
  - debug toggle,
  - start run action.
- Live timeline:
  - consumes SSE from `/api/runs/{run_id}/events`,
  - shows ordered event cards with timestamps and JSON payload.
- Side panels:
  - `Model`: latest model-related trace payload.
  - `Tools`: recent tool events.
  - `State`: latest state update / metrics.
- Final report viewer:
  - Markdown render via `react-markdown`.
- Run history:
  - fetches `GET /api/runs`,
  - allows replay/inspection of completed or running runs.
- Event filter:
  - simple text filter across event JSON payloads.

## Data Flow
1. On load, frontend calls `GET /api/runs`.
2. User starts a run via `POST /api/runs`.
3. Frontend fetches run snapshot with `GET /api/runs/{run_id}`.
4. If run is active, frontend opens `EventSource` to `/api/runs/{run_id}/events`.
5. Incoming events are merged by `sequence` to avoid duplicate cards.
6. On terminal events (`run.completed`, `run.failed`), frontend refreshes run snapshot and history.

## SSE Handling Details
- Uses browser `EventSource`.
- Reads generic SSE `data` messages; each message is a serialized backend `RunEvent`.
- Handles reconnect/close behavior by:
  - closing previous stream when switching runs,
  - updating connection state labels (`connecting`, `connected`, `closed`).

## Responsive Behavior
- Desktop: three-column main layout (`history`, `timeline`, `side panels`).
- Mobile/tablet: collapses to one-column layout (`@media (max-width: 1080px)`).
- Long event/tool payloads are shown in scrollable `<pre>` blocks.

## Dev and Build
From `research-agent/web/`:

1. Install:
```bash
npm install
```

2. Start dev server:
```bash
npm run dev
```

3. Production build:
```bash
npm run build
```

4. Preview build:
```bash
npm run preview
```

## Backend Integration
- Dev mode uses Vite proxy:
  - `/api/*` -> `http://127.0.0.1:8000`
- Production mode:
  - build output in `web/dist/`,
  - served by backend when `web/dist` exists.

## Dependencies
- `react`
- `react-dom`
- `react-markdown`
- `vite`
- `@vitejs/plugin-react`

## Limitations
- No auth/session isolation yet.
- Event search is full-text JSON match only (no structured filters).
- Very large payloads are shown raw and may need truncation controls in future.
