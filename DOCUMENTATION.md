# Research Agent Documentation

## 1. Purpose
This document explains how the current v1 agent is built, how it runs, and where to modify behavior safely.

## 2. Runtime Flow
1. `app.main` parses CLI args and loads settings.
2. `app.controller.run_agent` initializes `AgentState`.
3. `app.agent.run_loop` executes a bounded loop:
   - Build decision prompt from state.
   - Ask the configured LLM (Moonshot Kimi by default) for strict JSON decision.
   - Validate decision with Pydantic.
   - Execute tool when action is `tool`.
   - Update state (observations, sources, tool history).
   - Stop on `finish`, max steps, or failure threshold.
4. Final report is printed and optionally saved.

## 3. Key Files
- `app/models.py`: Typed contracts (`AgentDecision`, `AgentState`, `ToolResult`, etc.).
- `app/prompts.py`: System prompt + decision prompt builder.
- `app/llm/gemini_client.py`: LLM wrapper, retry, JSON extraction, fallback.
- `app/tool_registry.py`: Tool specs and default registration.
- `app/tool_executor.py`: Safe execution with normalized errors.
- `app/tools/*.py`: Tool implementations.
- `app/report_writer.py`: Markdown report synthesis.

## 4. Tools
### `search_web`
- Provider chain: DuckDuckGo HTML -> Brave HTML -> Yahoo HTML -> Bing RSS.
- Input: `query`, optional `max_results`.
- Output: normalized list of `{title, url, snippet}` plus provider attempt metadata.
- Notes:
  - Detects anti-bot challenge pages and records provider-blocked errors.
  - Uses neutral query variants (`base`, quoted base, optional `github`, optional `documentation`).
  - Ranks results to prefer primary sources (GitHub/docs/official-style pages) ahead of lower-signal links.

### `read_url`
- Fetches URL content with timeout and user-agent.
- Removes noisy tags and normalizes text.
- Blocks localhost/private hosts.
- Normalizes inaccessible-source responses (e.g., 402/403/429) with structured metadata:
  - `accessible`
  - `http_status`
  - `blocked_reason`

### `list_sources`
- Returns currently collected state sources.

### `save_report`
- Sanitizes filename.
- Restricts writes to configured output directory.

## 5. Decision Contract
Model must return JSON:
```json
{
  "action": "tool | finish",
  "tool_name": "string|null",
  "tool_args": "object|null",
  "reason": "string",
  "final_answer": "string|null"
}
```
Rules are enforced in `AgentDecision` validator.

## 6. Configuration
Settings from environment:
- `LLM_PROVIDER`
- `MOONSHOT_API_KEY`
- `LLM_BASE_URL`
- `LLM_MODEL`
- `LLM_TIMEOUT_SECONDS`
- `MAX_STEPS`
- `MAX_SEARCH_RESULTS`
- `REQUEST_TIMEOUT_SECONDS`
- `OUTPUT_DIR`
- `LOG_LEVEL`

## 7. Logging
- Console and file logging enabled by `app/logging_config.py`.
- Log file path: `logs/app.log`.
- Includes step decisions and tool execution summaries.

## 8. Failure Handling
- Decision parsing/shape failures raise and retry in LLM client.
- Tool failures are normalized into `ToolResult(success=False, error=...)`.
- `read_url` inaccessible pages are treated as normalized non-crashing tool failures instead of traceback-driven exceptions.
- Loop stops after repeated consecutive failures.
- Fallback report generated if no valid finish report is returned.
- `finish` decisions are blocked (when possible within remaining steps) if evidence quality is too weak.

## 9. Dependency Notes
- Core dependencies are declared in `pyproject.toml`.
- In environments missing optional runtime libs (`bs4`, `requests`, `tenacity`), the app degrades gracefully with clear errors/fallback.

## 10. Manual Runbook
1. `pip install -e .`
2. Create or update `.env` and set real `MOONSHOT_API_KEY`.
3. Recommended baseline:
   - `LLM_PROVIDER=moonshot`
   - `LLM_MODEL=kimi-k2.5`
   - `LLM_BASE_URL=https://api.moonshot.ai/v1`
   - `LLM_TIMEOUT_SECONDS=90`
4. Run:
```bash
python -m app.main "Research open-source agent frameworks" --save --output report.md
```
5. Check:
- Console output report
- `outputs/report.md`
- `logs/app.log`

## 11. Next Work (Before/With Testing)
- Tighten search URL normalization and provider resilience.
- Add stricter URL allow/deny policy options.
- Run tests together and fix failures.

## 12. Web Layer Documentation
Phase 10 web docs are split for clarity:
- Backend API/SSE architecture and run persistence: `WEB_BACKEND.md`
- Frontend console architecture and usage: `WEB_FRONTEND.md`

## 13. Evidence Quality Guards
- Duplicate `read_url` calls for the same URL are skipped.
- `read_url` responses are scored as high/low signal using simple heuristics (length + cookie/marketing noise checks).
- State tracks:
  - `read_urls`
  - `high_confidence_urls`
  - `low_quality_urls`
- Finishing requires at least two high-confidence sources from distinct domains unless max-step boundary has been reached.
- Non-finish loop exits now emit explicit termination reasons (e.g., repeated tool failures) instead of always reporting max-steps.
