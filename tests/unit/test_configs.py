from __future__ import annotations

from pathlib import Path

import pytest

from agent.configs import AgentConfig
from execution.taskset import load_task_meta


def test_agent_config_roundtrip_from_dict() -> None:
    original = AgentConfig(
        strategy="traceback-first",
        max_edits=4,
        use_tests=True,
        max_llm_calls=2,
        max_tokens_per_call=500,
        step_timeout_sec=12,
    )
    loaded = AgentConfig.from_dict(original.to_dict())
    assert loaded == original


def test_agent_config_rejects_invalid_strategy() -> None:
    with pytest.raises(ValueError):
        AgentConfig(strategy="does-not-exist")


def test_meta_validation_requires_expected_keys(tmp_path: Path) -> None:
    meta_path = tmp_path / "meta.json"
    meta_path.write_text(
        '{"task_id":"t1","category":"arithmetic","difficulty":"easy"}',
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        load_task_meta(meta_path)
