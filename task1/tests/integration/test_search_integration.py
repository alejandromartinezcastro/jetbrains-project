from __future__ import annotations

import json
from pathlib import Path
import sys

from adaptation import search
from agent.configs import AgentConfig


def _create_task(task_dir: Path, task_id: str, bug_code: str, tests_code: str) -> None:
    task_dir.mkdir(parents=True, exist_ok=True)
    (task_dir / "bug.py").write_text(bug_code, encoding="utf-8")
    (task_dir / "tests.py").write_text(tests_code, encoding="utf-8")
    (task_dir / "meta.json").write_text(
        json.dumps(
            {
                "task_id": task_id,
                "category": "arithmetic",
                "difficulty": "easy",
                "expected_behavior": "Simple arithmetic behavior",
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


def test_search_budget_small_produces_best_config(tmp_path: Path, monkeypatch) -> None:
    tasks_root = tmp_path / "tasks"
    _create_task(
        tasks_root / "task_a",
        "task_a",
        "def add(a, b):\n    return a - b\n",
        "from bug import add\n\ndef test_add():\n    assert add(2, 3) == 5\n",
    )
    _create_task(
        tasks_root / "task_b",
        "task_b",
        "def multiply(a, b):\n    return a + b\n",
        "from bug import multiply\n\ndef test_mul():\n    assert multiply(3, 4) == 12\n",
    )

    fast_config = AgentConfig(
        strategy="traceback-first",
        max_edits=1,
        use_tests=True,
        max_llm_calls=0,
        max_tokens_per_call=200,
        step_timeout_sec=10,
    )
    monkeypatch.setattr(search, "random_config", lambda rng: fast_config)
    monkeypatch.setattr(search, "default_base_config", lambda: fast_config)

    run_dir = tmp_path / "search_run"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "search",
            "--budget",
            "2",
            "--seed",
            "42",
            "--tasks-root",
            str(tasks_root),
            "--run-dir",
            str(run_dir),
        ],
    )
    search.main()

    report_path = run_dir / "search_report.json"
    best_config_path = run_dir / "best_config.json"
    assert report_path.exists()
    assert best_config_path.exists()

    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["budget"] == 2
    assert "best_candidate" in report
