from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import mean
from typing import Any


def _load_result_files(run_dir: Path) -> list[dict[str, Any]]:
    files = sorted(run_dir.glob("episodes/*/result.json"))
    results: list[dict[str, Any]] = []
    for file_path in files:
        payload = json.loads(file_path.read_text(encoding="utf-8"))
        if isinstance(payload, dict):
            results.append(payload)
    return results


def evaluate_run(run_dir: Path) -> dict[str, Any]:
    results = _load_result_files(run_dir)
    total = len(results)
    if total == 0:
        summary = {
            "run_dir": str(run_dir),
            "total_tasks": 0,
            "tasks_solved": 0,
            "success_rate": 0.0,
            "mean_steps": 0.0,
            "mean_llm_calls": 0.0,
            "mean_runtime_sec": 0.0,
            "error_reduction_rate": 0.0,
        }
        (run_dir / "summary.json").write_text(
            json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        return summary

    successes = sum(1 for item in results if bool(item.get("success")))
    steps = [int(item.get("steps", 0)) for item in results]
    llm_calls = [int(item.get("llm_calls", 0)) for item in results]
    runtime = [float(item.get("runtime_sec", 0.0)) for item in results]
    initial_failures = sum(1 for item in results if bool(item.get("initial_failed", True)))
    final_failures = sum(1 for item in results if bool(item.get("final_failed", True)))

    if initial_failures:
        error_reduction = (initial_failures - final_failures) / initial_failures
    else:
        error_reduction = 0.0

    summary = {
        "run_dir": str(run_dir),
        "total_tasks": total,
        "tasks_solved": successes,
        "success_rate": round(successes / total, 4),
        "mean_steps": round(mean(steps), 4),
        "mean_llm_calls": round(mean(llm_calls), 4),
        "mean_runtime_sec": round(mean(runtime), 4),
        "error_reduction_rate": round(error_reduction, 4),
    }
    (run_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return summary


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate run artifacts.")
    parser.add_argument("--run-dir", required=True)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    summary = evaluate_run(Path(args.run_dir))
    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
