"""List sources currently stored in state."""

from __future__ import annotations

from app.models import Source


def list_sources(*, sources: list[Source]) -> dict[str, object]:
    return {
        "count": len(sources),
        "sources": [source.model_dump(mode="json") for source in sources],
    }
