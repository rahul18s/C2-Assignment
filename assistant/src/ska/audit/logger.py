from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ska.config import Settings, Team, get_settings


def log_ask_outcome(
    *,
    team: Team | None,
    question: str,
    outcome: str,
    refused: bool,
    doc_ids: list[str] | None = None,
    settings: Settings | None = None,
) -> None:
    """Append one JSONL audit row — no API keys or document bodies."""
    cfg = settings or get_settings()
    path: Path = cfg.ska_audit_log_path
    path.parent.mkdir(parents=True, exist_ok=True)

    record: dict[str, Any] = {
        "timestamp": datetime.now(UTC).isoformat(),
        "tool": "ask",
        "team": team,
        "query": question[:500],
        "outcome": outcome,
        "refused": refused,
    }
    if doc_ids:
        record["doc_ids"] = sorted(set(doc_ids))

    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")