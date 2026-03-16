"""File safety helpers."""

from __future__ import annotations

import re
from pathlib import Path


def sanitize_filename(filename: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", filename).strip("._")
    if not cleaned:
        cleaned = "report"
    if len(cleaned) > 120:
        cleaned = cleaned[:120]
    if not cleaned.lower().endswith(".md"):
        cleaned = f"{cleaned}.md"
    return cleaned


def ensure_output_path(output_dir: Path, filename: str) -> Path:
    safe_name = sanitize_filename(filename)
    candidate = (output_dir / safe_name).resolve()
    output_root = output_dir.resolve()
    if output_root not in candidate.parents and candidate != output_root:
        raise ValueError("Invalid output path.")
    return candidate
