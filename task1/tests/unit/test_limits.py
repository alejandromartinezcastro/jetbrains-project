from __future__ import annotations

from pathlib import Path

from agent.base import BaseDebugAgent, ModelCallResult
from agent.configs import AgentConfig
from execution.testing import run_pytest


def _write_task(tmp_path: Path, bug_code: str, tests_code: str) -> Path:
    task_dir = tmp_path / "task"
    task_dir.mkdir()
    (task_dir / "bug.py").write_text(bug_code, encoding="utf-8")
    (task_dir / "tests.py").write_text(tests_code, encoding="utf-8")
    return task_dir


def test_max_llm_calls_zero_skips_model_call(tmp_path: Path) -> None:
    task_dir = _write_task(
        tmp_path,
        bug_code="def add(a, b):\n    return a - b\n",
        tests_code=(
            "from bug import add\n\n"
            "def test_add():\n"
            "    assert add(2, 3) == 5\n"
        ),
    )
    called = {"count": 0}

    def fake_call_model(prompt: str, max_tokens: int) -> ModelCallResult:
        called["count"] += 1
        return ModelCallResult(
            text="```python\ndef add(a, b):\n    return a + b\n```",
            usage={"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
        )

    agent = BaseDebugAgent(model="dummy-model", api_key="dummy-key")
    agent._call_model = fake_call_model  # type: ignore[method-assign]
    config = AgentConfig(
        strategy="traceback-first",
        max_edits=2,
        use_tests=True,
        max_llm_calls=0,
        max_tokens_per_call=400,
        step_timeout_sec=10,
    )

    _, trace = agent.solve(task_dir, config)
    assert called["count"] == 0
    assert any(event.status == "limit_reached" for event in trace)


def test_step_timeout_is_enforced(tmp_path: Path) -> None:
    task_dir = _write_task(
        tmp_path,
        bug_code="def noop():\n    return 1\n",
        tests_code=(
            "import time\n\n"
            "def test_slow():\n"
            "    time.sleep(2)\n"
            "    assert True\n"
        ),
    )
    result = run_pytest(task_dir, timeout_sec=1)
    assert not result.passed
    assert result.timed_out


def test_max_tokens_passed_to_openai_client() -> None:
    captured: dict[str, int] = {}

    class FakeUsage:
        prompt_tokens = 3
        completion_tokens = 7
        total_tokens = 10

    class FakeMessage:
        content = "```python\ndef fixed():\n    return 1\n```"

    class FakeChoice:
        message = FakeMessage()

    class FakeCompletion:
        choices = [FakeChoice()]
        usage = FakeUsage()

    class FakeCompletions:
        def create(self, **kwargs):
            captured["max_tokens"] = kwargs["max_tokens"]
            return FakeCompletion()

    class FakeChat:
        completions = FakeCompletions()

    class FakeClient:
        chat = FakeChat()

    agent = BaseDebugAgent(model="dummy-model", api_key="dummy-key", client=FakeClient())
    agent._call_model(prompt="prompt", max_tokens=321)
    assert captured["max_tokens"] == 321
