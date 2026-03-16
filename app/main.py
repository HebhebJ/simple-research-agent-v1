"""CLI entrypoint for the research agent."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from app.config import load_settings
from app.controller import run_agent
from app.logging_config import setup_logging
from app.utils.file_utils import ensure_output_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the research agent.")
    parser.add_argument("query", help="Research request")
    parser.add_argument("--save", action="store_true", help="Save final report")
    parser.add_argument(
        "--output",
        default="report.md",
        help="Output filename (used only with --save)",
    )
    parser.add_argument(
        "--max-steps",
        type=int,
        default=None,
        help="Override max agent steps for this run.",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug logging for this run.",
    )
    return parser.parse_args()


def _save_report(content: str, base_dir: Path, filename: str) -> Path:
    base_dir.mkdir(parents=True, exist_ok=True)
    destination = ensure_output_path(base_dir, filename)
    destination.write_text(content, encoding="utf-8")
    return destination


def main() -> None:
    args = parse_args()
    settings = load_settings()
    if args.max_steps is not None:
        if args.max_steps <= 0:
            raise ValueError("--max-steps must be > 0.")
        settings.max_steps = args.max_steps
    if args.debug:
        settings.log_level = "DEBUG"
    setup_logging(settings.log_level)

    logger = logging.getLogger("app.main")
    logger.info("Starting run for query: %s", args.query)
    logger.info(
        "Runtime config provider=%s model=%s max_steps=%s max_search_results=%s tool_timeout=%ss llm_timeout=%ss output_dir=%s",
        settings.llm_provider,
        settings.llm_model,
        settings.max_steps,
        settings.max_search_results,
        settings.request_timeout_seconds,
        settings.llm_timeout_seconds,
        settings.output_dir,
    )

    state = run_agent(args.query, settings)
    print(state.final_report or "No report generated.")

    if args.save and state.final_report:
        saved = _save_report(state.final_report, settings.output_dir, args.output)
        logger.info("Report saved at %s", saved)
        print(f"\nSaved report: {saved}")


if __name__ == "__main__":
    main()
