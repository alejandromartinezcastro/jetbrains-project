from __future__ import annotations

import json
import os
import random
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


ALLOWED_STRATEGIES = (
    "traceback-first",
    "traceback-first-strict",
    "minimal-edit",
)


def _read_int_env(name: str, fallback: int) -> int:
    raw = os.getenv(name)
    if raw is None:
        return fallback
    try:
        value = int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer, got {raw!r}") from exc
    if value <= 0:
        raise ValueError(f"{name} must be > 0, got {value}")
    return value


def _read_nonneg_int_env(name: str, fallback: int) -> int:
    raw = os.getenv(name)
    if raw is None:
        return fallback
    try:
        value = int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer, got {raw!r}") from exc
    if value < 0:
        raise ValueError(f"{name} must be >= 0, got {value}")
    return value


@dataclass(frozen=True)
class AgentConfig:
    strategy: str = "traceback-first"
    max_edits: int = 3
    use_tests: bool = True
    max_llm_calls: int = 4
    max_tokens_per_call: int = 700
    step_timeout_sec: int = 20

    def __post_init__(self) -> None:
        if self.strategy not in ALLOWED_STRATEGIES:
            raise ValueError(
                f"strategy must be one of {ALLOWED_STRATEGIES}, got {self.strategy!r}"
            )
        if self.max_edits <= 0:
            raise ValueError("max_edits must be > 0")
        if self.max_llm_calls < 0:
            raise ValueError("max_llm_calls must be >= 0")
        if self.max_tokens_per_call <= 0:
            raise ValueError("max_tokens_per_call must be > 0")
        if self.step_timeout_sec <= 0:
            raise ValueError("step_timeout_sec must be > 0")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, sort_keys=True)

    def write_json(self, path: Path) -> None:
        path.write_text(self.to_json() + "\n", encoding="utf-8")

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AgentConfig":
        return cls(
            strategy=str(data.get("strategy", "traceback-first")),
            max_edits=int(data.get("max_edits", 3)),
            use_tests=bool(data.get("use_tests", True)),
            max_llm_calls=int(data.get("max_llm_calls", 4)),
            max_tokens_per_call=int(data.get("max_tokens_per_call", 700)),
            step_timeout_sec=int(data.get("step_timeout_sec", 20)),
        )

    @classmethod
    def from_json_path(cls, path: Path) -> "AgentConfig":
        payload = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError(f"{path} must contain a JSON object")
        return cls.from_dict(payload)


def default_base_config() -> AgentConfig:
    return AgentConfig(
        strategy="traceback-first",
        max_edits=_read_int_env("MAX_EDITS", 3),
        use_tests=True,
        max_llm_calls=_read_nonneg_int_env("MAX_LLM_CALLS", 4),
        max_tokens_per_call=_read_int_env("MAX_TOKENS_PER_CALL", 700),
        step_timeout_sec=_read_int_env("STEP_TIMEOUT_SEC", 20),
    )


def random_config(rng: random.Random) -> AgentConfig:
    strategy = rng.choice(ALLOWED_STRATEGIES)
    max_edits = rng.choice([1, 2, 3, 4, 5])
    max_llm_calls = rng.choice([1, 2, 3, 4, 5, 6])
    max_tokens = rng.choice([300, 500, 700, 900, 1200])
    timeout = rng.choice([10, 15, 20, 25, 30])
    return AgentConfig(
        strategy=strategy,
        max_edits=max_edits,
        use_tests=True,
        max_llm_calls=max_llm_calls,
        max_tokens_per_call=max_tokens,
        step_timeout_sec=timeout,
    )


def load_config(config_path: str | None) -> AgentConfig:
    if config_path is None:
        return default_base_config()
    return AgentConfig.from_json_path(Path(config_path))
