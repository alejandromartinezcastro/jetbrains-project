from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import time
from typing import Iterable

from agent.base import BaseDebugAgent
from agent.configs import AgentConfig, load_config
from execution.taskset import TaskSpec, load_tasks, split_tasks
from execution.testing import TestRunResult, run_pytest
from execution.trace import TraceEvent, utc_now_iso, write_trace_jsonl


def _timestamp_slug() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")


@dataclass
class EpisodeResult:
    task_id: str
    success: bool
    steps: int
    llm_calls: int
    runtime_sec: float
    initial_failed: bool
    final_failed: bool
    trace_path: str
    result_path: str

    def to_dict(self) -> dict:
        return asdict(self)


def _copy_task_files(task: TaskSpec, workdir: Path) -> None:
    workdir.mkdir(parents=True, exist_ok=True)
    for filename in ("bug.py", "tests.py", "meta.json"):
        shutil.copy2(task.path / filename, workdir / filename)


def _trace_llm_calls(events: Iterable[TraceEvent]) -> int:
    return sum(1 for event in events if event.action == "llm_fix_proposal")


def _detect_initial_failure(events: list[TraceEvent]) -> bool:
    for event in events:
        if event.action == "run_tests":
            return event.status != "pass"
    return True


def _write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _default_run_dir(agent: str, split: str) -> Path:
    return Path("experiments") / "results" / f"run_{_timestamp_slug()}_{agent}_{split}"


def _error_test_result(message: str) -> TestRunResult:
    return TestRunResult(
        passed=False,
        stdout="",
        stderr=message,
        return_code=1,
        timed_out=False,
    )


def run_episode(
    task: TaskSpec,
    episode_dir: Path,
    agent: BaseDebugAgent,
    config: AgentConfig,
) -> EpisodeResult:
    workdir = episode_dir / "workdir"
    _copy_task_files(task, workdir)

    trace_events: list[TraceEvent] = []
    final_test: TestRunResult = _error_test_result("episode did not execute")
    candidate_code = (workdir / "bug.py").read_text(encoding="utf-8")
    started = time.perf_counter()

    try:
        candidate_code, trace_events = agent.solve(workdir, config)
        (workdir / "bug.py").write_text(candidate_code.rstrip() + "\n", encoding="utf-8")
        final_test = run_pytest(workdir, timeout_sec=config.step_timeout_sec)
        trace_events.append(
            TraceEvent(
                timestamp=utc_now_iso(),
                action="final_validation",
                input_summary="final pytest check after solve()",
                output_summary=(final_test.traceback_text or "pytest passed").strip(),
                diff="",
                traceback=final_test.traceback_text,
                cost_estimate={},
                status="pass" if final_test.passed else "fail",
            )
        )
    except Exception as exc:
        trace_events.append(
            TraceEvent(
                timestamp=utc_now_iso(),
                action="episode_error",
                input_summary="exception while solving episode",
                output_summary=str(exc),
                diff="",
                traceback=str(exc),
                cost_estimate={},
                status="error",
            )
        )
        final_test = _error_test_result(str(exc))

    runtime = time.perf_counter() - started

    trace_path = episode_dir / "episode.jsonl"
    result_path = episode_dir / "result.json"
    write_trace_jsonl(trace_path, trace_events)

    initial_failed = _detect_initial_failure(trace_events)
    final_failed = not final_test.passed
    result = EpisodeResult(
        task_id=task.task_id,
        success=final_test.passed,
        steps=len(trace_events),
        llm_calls=_trace_llm_calls(trace_events),
        runtime_sec=round(runtime, 4),
        initial_failed=initial_failed,
        final_failed=final_failed,
        trace_path=str(trace_path),
        result_path=str(result_path),
    )
    _write_json(
        result_path,
        {
            **result.to_dict(),
            "final_stdout": final_test.stdout,
            "final_stderr": final_test.stderr,
            "task_path": str(task.path),
        },
    )
    return result


def run_tasks(
    tasks: list[TaskSpec],
    agent_name: str,
    config: AgentConfig,
    run_dir: Path,
    model: str | None = None,
    split_name: str = "custom",
) -> list[EpisodeResult]:
    run_dir.mkdir(parents=True, exist_ok=True)
    episodes_dir = run_dir / "episodes"
    episodes_dir.mkdir(parents=True, exist_ok=True)

    agent = BaseDebugAgent(model=model)
    results: list[EpisodeResult] = []
    for task in tasks:
        episode_dir = episodes_dir / task.task_id
        episode_dir.mkdir(parents=True, exist_ok=True)
        results.append(run_episode(task, episode_dir, agent, config))

    _write_json(
        run_dir / "run_meta.json",
        {
            "created_at": utc_now_iso(),
            "agent": agent_name,
            "split": split_name,
            "task_count": len(tasks),
            "task_ids": [task.task_id for task in tasks],
            "config": config.to_dict(),
        },
    )
    _write_json(
        run_dir / "run_results.json",
        {
            "episodes": [result.to_dict() for result in results],
        },
    )
    config.write_json(run_dir / "config.json")
    return results


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run debugging episodes on a task split.")
    parser.add_argument("--agent", choices=["base", "specialized"], required=True)
    parser.add_argument("--split", choices=["train", "holdout"], required=True)
    parser.add_argument("--task-id", help="Optional single task id to run.")
    parser.add_argument("--config", help="Optional JSON file with AgentConfig.")
    parser.add_argument("--tasks-root", default="tasks")
    parser.add_argument("--run-dir", help="Optional output directory.")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--model", help="Optional OpenAI model override.")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    tasks = load_tasks(Path(args.tasks_root))
    train_tasks, holdout_tasks = split_tasks(tasks, seed=args.seed)
    selected = train_tasks if args.split == "train" else holdout_tasks

    if args.task_id:
        selected = [task for task in selected if task.task_id == args.task_id]
        if not selected:
            raise ValueError(f"Task {args.task_id!r} not found in split {args.split}")

    config = load_config(args.config)
    run_dir = Path(args.run_dir) if args.run_dir else _default_run_dir(args.agent, args.split)
    run_tasks(
        tasks=selected,
        agent_name=args.agent,
        config=config,
        run_dir=run_dir,
        model=args.model,
        split_name=args.split,
    )
    print(str(run_dir))


if __name__ == "__main__":
    main()
