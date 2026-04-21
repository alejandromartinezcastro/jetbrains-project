from __future__ import annotations

from adaptation.selection import select_best


def test_select_best_uses_success_then_llm_calls_then_steps() -> None:
    candidates = [
        {
            "label": "a",
            "success_rate": 0.8,
            "mean_llm_calls": 2.0,
            "mean_steps": 5.0,
        },
        {
            "label": "b",
            "success_rate": 0.8,
            "mean_llm_calls": 1.0,
            "mean_steps": 9.0,
        },
        {
            "label": "c",
            "success_rate": 0.7,
            "mean_llm_calls": 0.0,
            "mean_steps": 2.0,
        },
        {
            "label": "d",
            "success_rate": 0.8,
            "mean_llm_calls": 1.0,
            "mean_steps": 4.0,
        },
    ]
    best = select_best(candidates)
    assert best["label"] == "d"
