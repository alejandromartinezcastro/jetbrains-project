from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import random
from typing import Any


@dataclass(frozen=True)
class TaskSpec:
    task_id: str
    path: Path
    category: str
    difficulty: str
    expected_behavior: str
    variant_of: str | None = None


REQUIRED_META_KEYS = ("task_id", "category", "difficulty", "expected_behavior")


def load_task_meta(meta_path: Path) -> dict[str, Any]:
    payload = json.loads(meta_path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"{meta_path} must contain a JSON object")
    missing = [key for key in REQUIRED_META_KEYS if key not in payload]
    if missing:
        raise ValueError(f"{meta_path} missing required keys: {', '.join(missing)}")
    return payload


def load_tasks(tasks_root: Path) -> list[TaskSpec]:
    task_dirs = [path for path in sorted(tasks_root.iterdir()) if path.is_dir()]
    tasks: list[TaskSpec] = []
    for task_dir in task_dirs:
        meta_path = task_dir / "meta.json"
        bug_path = task_dir / "bug.py"
        tests_path = task_dir / "tests.py"
        if not (meta_path.exists() and bug_path.exists() and tests_path.exists()):
            continue
        meta = load_task_meta(meta_path)
        tasks.append(
            TaskSpec(
                task_id=str(meta["task_id"]),
                path=task_dir,
                category=str(meta["category"]),
                difficulty=str(meta["difficulty"]),
                expected_behavior=str(meta["expected_behavior"]),
                variant_of=str(meta["variant_of"]) if meta.get("variant_of") else None,
            )
        )
    if not tasks:
        raise ValueError(f"No valid tasks found under {tasks_root}")
    return tasks


def split_tasks(
    tasks: list[TaskSpec], seed: int, train_ratio: float = 0.8
) -> tuple[list[TaskSpec], list[TaskSpec]]:
    if not tasks:
        return [], []
    if not 0 < train_ratio < 1:
        raise ValueError("train_ratio must be between 0 and 1")
    shuffled = list(tasks)
    random.Random(seed).shuffle(shuffled)
    train_size = max(1, int(len(shuffled) * train_ratio))
    if train_size >= len(shuffled):
        train_size = len(shuffled) - 1
    train = shuffled[:train_size]
    holdout = shuffled[train_size:]
    return train, holdout
