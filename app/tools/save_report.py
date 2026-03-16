"""Persist report content in outputs directory."""

from __future__ import annotations

from pathlib import Path

from app.utils.file_utils import ensure_output_path


def save_report(*, filename: str, content: str, output_dir: str = "outputs") -> dict[str, str]:
    root = Path(output_dir)
    root.mkdir(parents=True, exist_ok=True)
    destination = ensure_output_path(root, filename)
    destination.write_text(content, encoding="utf-8")
    return {"saved_path": str(destination), "status": "ok"}
