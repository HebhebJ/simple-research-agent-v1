# Research Agent v1

Framework-free Python research agent (v1) with:
- Moonshot Kimi reasoning
- a typed, controlled tool loop
- FastAPI backend with SSE run streaming
- React web console for live observability

## Features
- CLI research runs with step limits and debug mode
- Tools: `search_web`, `read_url`, `list_sources`, `save_report`
- Structured state and decision validation via Pydantic
- Final Markdown report generation with source tracking
- Web API for run history, events, and artifacts

## Screenshots
Web console with real run history and event timeline:

![Web Console Run 1](assets/screenshots/web-console-run-1.png)
![Web Console Run 2](assets/screenshots/web-console-run-2.png)

## Tech Stack
- Backend: Python 3.11+, FastAPI, Pydantic
- LLM: Moonshot (`chat/completions` compatible API)
- Frontend: React + Vite

## Quick Start
### 1. Install
```bash
pip install -e .
```

### 2. Configure environment
Copy `.env.example` to `.env` and set:
- `MOONSHOT_API_KEY` (required)
- optional overrides: `LLM_MODEL`, `LLM_BASE_URL`, `MAX_STEPS`, `LOG_LEVEL`, etc.

### 3. Run from CLI
```bash
python -m app.main "Research top AI automation startups"
```

### 4. Run web backend
```bash
python -m app.web.main
```

### 5. Run web frontend (dev)
```bash
cd web
npm install
npm run dev
```

## Common Commands
Save report:
```bash
python -m app.main "Compare n8n vs Make for AI automation" --save --output n8n-vs-make.md
```

Debug with custom step limit:
```bash
python -m app.main "Find trending ecommerce categories in GCC" --max-steps 8 --debug
```

## CLI Options
- `--save` save final report
- `--output <filename>` output file name inside `outputs/`
- `--max-steps <int>` override step limit for this run
- `--debug` enable debug logging

## Environment Variables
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

## Project Layout
```text
research-agent/
  app/
    agent.py
    controller.py
    main.py
    models.py
    prompts.py
    llm/
    tools/
    web/
  web/
  outputs/
  logs/
  README.md
  DOCUMENTATION.md
  WEB_BACKEND.md
  WEB_FRONTEND.md
  pyproject.toml
```

## Notes
- Search uses multiple providers and can degrade gracefully when blocked.
- Web content is treated as untrusted data by prompt policy.
- Run artifacts are persisted under `outputs/runs/`.

## Documentation
- [DOCUMENTATION.md](DOCUMENTATION.md)
- [WEB_BACKEND.md](WEB_BACKEND.md)
- [WEB_FRONTEND.md](WEB_FRONTEND.md)
- [PROJECT_PLAN.md](PROJECT_PLAN.md)
