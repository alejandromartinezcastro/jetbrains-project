from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def _load_json(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return payload


def _render_table(headers: list[str], rows: list[list[str]]) -> str:
    widths = [len(header) for header in headers]
    for row in rows:
        for index, cell in enumerate(row):
            widths[index] = max(widths[index], len(cell))
    sep = " | "
    header_line = sep.join(header.ljust(widths[i]) for i, header in enumerate(headers))
    divider = "-+-".join("-" * width for width in widths)
    body_lines = [
        sep.join(cell.ljust(widths[i]) for i, cell in enumerate(row))
        for row in rows
    ]
    return "\n".join([header_line, divider, *body_lines])


def _format_metric(value: Any) -> str:
    try:
        return f"{float(value):.4f}"
    except (TypeError, ValueError):
        return str(value)


def analyze_search_run(run_dir: Path) -> str:
    report = _load_json(run_dir / "search_report.json")
    leaderboard = report.get("leaderboard", [])
    rows: list[list[str]] = []
    for candidate in leaderboard[:10]:
        rows.append(
            [
                str(candidate.get("label")),
                _format_metric(candidate.get("success_rate")),
                _format_metric(candidate.get("mean_llm_calls")),
                _format_metric(candidate.get("mean_steps")),
            ]
        )
    train_table = _render_table(
        headers=["label", "success_rate", "mean_llm_calls", "mean_steps"],
        rows=rows,
    )

    holdout = report.get("holdout_comparison", {})
    baseline = holdout.get("baseline", {})
    specialized = holdout.get("specialized", {})
    comparison_rows = [
        ["baseline", _format_metric(baseline.get("success_rate")), _format_metric(baseline.get("mean_llm_calls")), _format_metric(baseline.get("mean_steps"))],
        ["specialized", _format_metric(specialized.get("success_rate")), _format_metric(specialized.get("mean_llm_calls")), _format_metric(specialized.get("mean_steps"))],
        ["delta", _format_metric(holdout.get("delta_success_rate")), _format_metric(holdout.get("delta_mean_llm_calls")), _format_metric(holdout.get("delta_mean_steps"))],
    ]
    holdout_table = _render_table(
        headers=["agent", "success_rate", "mean_llm_calls", "mean_steps"],
        rows=comparison_rows,
    )

    return (
        f"Run directory: {run_dir}\n\n"
        f"Top train candidates:\n{train_table}\n\n"
        f"Holdout comparison:\n{holdout_table}\n"
    )


def analyze_generic_run(run_dir: Path) -> str:
    summary = _load_json(run_dir / "summary.json")
    rows = [[key, _format_metric(value)] for key, value in summary.items()]
    return _render_table(["metric", "value"], rows)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Analyze experiment outputs.")
    parser.add_argument("--run-dir", required=True)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    run_dir = Path(args.run_dir)
    search_report = run_dir / "search_report.json"
    if search_report.exists():
        print(analyze_search_run(run_dir))
    else:
        print(analyze_generic_run(run_dir))


if __name__ == "__main__":
    main()
