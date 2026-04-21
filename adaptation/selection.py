from __future__ import annotations

from typing import Any


def ranking_key(record: dict[str, Any]) -> tuple[float, float, float, str]:
    success_rate = float(record.get("success_rate", 0.0))
    mean_llm_calls = float(record.get("mean_llm_calls", 999999))
    mean_steps = float(record.get("mean_steps", 999999))
    label = str(record.get("label", ""))
    # Sort descending on success_rate, ascending on llm_calls and steps.
    return (-success_rate, mean_llm_calls, mean_steps, label)


def select_best(candidates: list[dict[str, Any]]) -> dict[str, Any]:
    if not candidates:
        raise ValueError("No candidates available for selection")
    ranked = sorted(candidates, key=ranking_key)
    return ranked[0]
