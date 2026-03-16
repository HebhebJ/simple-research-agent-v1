"""Markdown report generation."""

from __future__ import annotations

from app.models import Source


def build_report(query: str, findings: list[str], sources: list[Source]) -> str:
    lines = [f"# Research Report", "", f"## Query", query, "", "## Findings"]
    if findings:
        lines.extend([f"- {item}" for item in findings])
    else:
        lines.append("- No findings collected yet.")

    lines.extend(["", "## Sources"])
    if sources:
        lines.extend([f"- [{source.title}]({source.url})" for source in sources])
    else:
        lines.append("- No sources recorded.")
    return "\n".join(lines)


def build_no_sources_report(query: str, observations: list[str], max_steps: int) -> str:
    lines = [
        "# Research Report",
        "",
        "## Status",
        "Unable to produce a source-grounded report.",
        "",
        "## Query",
        query,
        "",
        "## Why This Run Stopped",
        f"- The loop finished within {max_steps} step(s) without collecting sources.",
    ]
    if observations:
        lines.append("- Latest observations:")
        lines.extend([f"  - {item}" for item in observations[-5:]])
    else:
        lines.append("- No tool observations were recorded.")
    lines.extend(
        [
            "",
            "## Next Actions",
            "- Retry with broader search queries or a different search provider.",
            "- Increase `MAX_STEPS` only after search output is non-empty.",
            "- Verify network/provider access for external tools.",
        ]
    )
    return "\n".join(lines)
