from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
import json
from typing import Any


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class TraceEvent:
    timestamp: str
    action: str
    input_summary: str
    output_summary: str
    diff: str
    traceback: str
    cost_estimate: dict[str, Any]
    status: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def write_trace_jsonl(path: Path, events: list[TraceEvent]) -> None:
    lines = [json.dumps(event.to_dict(), ensure_ascii=True) for event in events]
    path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
