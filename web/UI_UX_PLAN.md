# UI/UX Master Plan

## Intent
Design a production-grade "research cockpit" that is fast to scan during live runs, stable under long event streams, and consistent across desktop/mobile.

## Design Principles
- Prioritize signal over decoration: all visuals must improve comprehension.
- Keep information hierarchy strict: compose -> monitor -> inspect -> report.
- Reduce cognitive load with repeatable component patterns and clear status semantics.
- Treat observability payloads as first-class content with progressive disclosure.

## Color Palette
Use semantic design tokens in CSS variables:

- `--brand-900: #072a3a` (deep header anchor)
- `--brand-700: #0d4f6f` (primary action support)
- `--brand-600: #136f8a` (interactive focus/active states)
- `--brand-500: #1f8a70` (accent highlights)
- `--brand-300: #9ad2c2` (soft atmospheric tint)
- `--bg-0: #f4f8fb`, `--bg-1: #eaf1f6`, `--bg-2: #ffffff`
- `--line: #c7d7e2`, `--line-strong: #8da8ba`
- `--ink-900: #102331`, `--ink-700: #2d4658`, `--ink-500: #5f7382`
- State colors: `--ok: #20744a`, `--bad: #a23a3a`, `--live: #145da0`, `--wait: #788896`

## Typography
- Primary UI text: `Sora`.
- Technical/meta labels: `JetBrains Mono`.
- Rules:
  - Use monospaced style only for panel titles/status metadata.
  - Keep report content in regular sans-serif for long-form readability.

## Spacing and Shape
- 4-tier spacing scale: 6/10/14/18 px.
- Border radius scale: 10/14/18 px.
- Shadows: low-contrast depth (`--shadow-sm`, `--shadow-md`) only on container surfaces.

## Component Architecture
Current component map in `web/src/components/`:
- `layout/HeaderBar`
- `composer/RunComposer`
- `history/RunHistory`
- `timeline/TimelinePanel`
- `inspectors/ModelPanel`
- `inspectors/ToolsPanel`
- `inspectors/StatePanel`
- `report/RunTotalsPanel`
- `report/ReportPanel`
- `ui/StatusChip`
- `ui/MetricCard`

Shared utilities:
- `web/src/lib/formatters.js` for formatting, status tone logic, event summaries, and safe JSON rendering.

## UX Upgrades Roadmap
1. Information architecture hardening
- Keep sticky controls for timeline while events scroll.
- Maintain explicit loading/empty/error states in all data panels.
- Add compact status context in header (active run, counts, current state).

2. Interaction quality
- Keyboard shortcut parity (`Ctrl/Cmd + Enter`) for run start.
- Preserve/restore timeline filters per selected run (next iteration).
- Add "Jump to latest" control for very long timelines (next iteration).

3. Observability readability
- Keep summaries up-front; raw JSON behind `details` to avoid noise.
- Introduce structured event field renderers for top event types (next iteration).

4. Responsive behavior
- One-column collapse under `1200px`.
- Reduce scroll-region heights on mobile to avoid nested-scroll fatigue.

## Frontend Best Practices Checklist
- Single-responsibility components and small props contracts.
- Reusable semantic primitives (`StatusChip`, `MetricCard`).
- Design-token-only colors and spacing in CSS (no ad hoc hardcoded values in JSX).
- Defensive rendering (`safeJson`) for untrusted payloads.
- Stable state transitions for SSE dedupe and sequence ordering.

## Next Iteration Targets
- Add component tests for `TimelinePanel`, `RunHistory`, and `ReportPanel`.
- Add accessibility pass: aria labels, focus order audit, color contrast verification.
- Add list virtualization for timeline and tools if payload volume grows.
