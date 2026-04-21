from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import random
from typing import Any

from adaptation.selection import select_best
from agent.configs import AgentConfig, default_base_config, random_config
from evaluation.evaluator import evaluate_run
from execution.runner import run_tasks
from execution.taskset import TaskSpec, load_tasks, split_tasks


def _timestamp_slug() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _evaluate_config(
    *,
    config: AgentConfig,
    tasks: list[TaskSpec],
    run_dir: Path,
    label: str,
    split_name: str,
    model: str | None,
) -> dict[str, Any]:
    run_tasks(
        tasks=tasks,
        agent_name="specialized",
        config=config,
        run_dir=run_dir,
        model=model,
        split_name=split_name,
    )
    summary = evaluate_run(run_dir)
    return {
        "label": label,
        "config": config.to_dict(),
        **summary,
    }


def _default_search_run_dir() -> Path:
    return Path("experiments") / "results" / f"search_{_timestamp_slug()}"


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Random-search adaptation loop.")
    parser.add_argument("--budget", type=int, default=30)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--tasks-root", default="tasks")
    parser.add_argument("--run-dir", help="Optional output directory.")
    parser.add_argument("--model", help="Optional OpenAI model override.")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    if args.budget <= 0:
        raise ValueError("budget must be > 0")

    rng = random.Random(args.seed)
    tasks = load_tasks(Path(args.tasks_root))
    train_tasks, holdout_tasks = split_tasks(tasks, seed=args.seed, train_ratio=0.8)
    run_root = Path(args.run_dir) if args.run_dir else _default_search_run_dir()
    run_root.mkdir(parents=True, exist_ok=True)

    _write_json(
        run_root / "split.json",
        {
            "seed": args.seed,
            "train_task_ids": [task.task_id for task in train_tasks],
            "holdout_task_ids": [task.task_id for task in holdout_tasks],
        },
    )

    baseline_config = default_base_config()
    baseline_train = _evaluate_config(
        config=baseline_config,
        tasks=train_tasks,
        run_dir=run_root / "baseline_train",
        label="baseline_train",
        split_name="train",
        model=args.model,
    )

    candidates: list[dict[str, Any]] = []
    for index in range(args.budget):
        config = random_config(rng)
        label = f"candidate_{index:03d}"
        candidate_run_dir = run_root / "candidates" / label
        candidate = _evaluate_config(
            config=config,
            tasks=train_tasks,
            run_dir=candidate_run_dir,
            label=label,
            split_name="train",
            model=args.model,
        )
        candidates.append(candidate)

    best_candidate = select_best(candidates)
    best_config = AgentConfig.from_dict(best_candidate["config"])
    best_config.write_json(run_root / "best_config.json")

    baseline_holdout = _evaluate_config(
        config=baseline_config,
        tasks=holdout_tasks,
        run_dir=run_root / "baseline_holdout",
        label="baseline_holdout",
        split_name="holdout",
        model=args.model,
    )
    best_holdout = _evaluate_config(
        config=best_config,
        tasks=holdout_tasks,
        run_dir=run_root / "best_holdout",
        label="best_holdout",
        split_name="holdout",
        model=args.model,
    )

    leaderboard = sorted(candidates, key=lambda item: (-item["success_rate"], item["mean_llm_calls"], item["mean_steps"]))  # type: ignore[index]
    report = {
        "seed": args.seed,
        "budget": args.budget,
        "train_task_count": len(train_tasks),
        "holdout_task_count": len(holdout_tasks),
        "baseline_train": baseline_train,
        "best_candidate": best_candidate,
        "leaderboard": leaderboard,
        "holdout_comparison": {
            "baseline": baseline_holdout,
            "specialized": best_holdout,
            "delta_success_rate": round(
                float(best_holdout["success_rate"]) - float(baseline_holdout["success_rate"]),
                4,
            ),
            "delta_mean_llm_calls": round(
                float(best_holdout["mean_llm_calls"]) - float(baseline_holdout["mean_llm_calls"]),
                4,
            ),
            "delta_mean_steps": round(
                float(best_holdout["mean_steps"]) - float(baseline_holdout["mean_steps"]),
                4,
            ),
        },
    }
    _write_json(run_root / "search_report.json", report)
    print(str(run_root))


if __name__ == "__main__":
    main()
