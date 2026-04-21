from __future__ import annotations

from pathlib import Path

from agent.configs import AgentConfig
from evaluation.evaluator import evaluate_run
from execution.runner import run_tasks
from execution.taskset import load_tasks, split_tasks


def test_evaluator_generates_summary_file(tmp_path: Path) -> None:
    tasks = load_tasks(Path("tasks"))
    train_tasks, _ = split_tasks(tasks, seed=42)
    selected = train_tasks[:2]
    run_dir = tmp_path / "eval_run"
    config = AgentConfig(
        strategy="traceback-first",
        max_edits=1,
        use_tests=True,
        max_llm_calls=0,
        max_tokens_per_call=300,
        step_timeout_sec=10,
    )

    run_tasks(
        tasks=selected,
        agent_name="base",
        config=config,
        run_dir=run_dir,
        model="dummy-model",
        split_name="train",
    )
    summary = evaluate_run(run_dir)

    assert (run_dir / "summary.json").exists()
    assert summary["total_tasks"] == 2
    assert "success_rate" in summary
    assert "error_reduction_rate" in summary
