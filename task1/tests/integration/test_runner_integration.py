from __future__ import annotations

from pathlib import Path

from agent.configs import AgentConfig
from execution.runner import run_tasks
from execution.taskset import load_tasks, split_tasks


def test_runner_creates_episode_artifacts(tmp_path: Path) -> None:
    tasks = load_tasks(Path("tasks"))
    train_tasks, _ = split_tasks(tasks, seed=42)
    selected = [train_tasks[0]]
    run_dir = tmp_path / "runner_run"
    config = AgentConfig(
        strategy="traceback-first",
        max_edits=1,
        use_tests=True,
        max_llm_calls=0,
        max_tokens_per_call=300,
        step_timeout_sec=10,
    )

    results = run_tasks(
        tasks=selected,
        agent_name="base",
        config=config,
        run_dir=run_dir,
        model="dummy-model",
        split_name="train",
    )
    assert len(results) == 1

    episode_dir = run_dir / "episodes" / selected[0].task_id
    assert (episode_dir / "episode.jsonl").exists()
    assert (episode_dir / "result.json").exists()
    assert (run_dir / "run_meta.json").exists()
    assert (run_dir / "run_results.json").exists()
    assert (run_dir / "config.json").exists()
