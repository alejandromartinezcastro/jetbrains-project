from __future__ import annotations

from dataclasses import dataclass
import difflib
import os
from pathlib import Path
import re
from typing import Any

from agent.configs import AgentConfig
from agent.env_loader import load_local_env
from execution.testing import run_pytest
from execution.trace import TraceEvent, utc_now_iso


try:
    from openai import OpenAI
except ImportError:  # pragma: no cover - dependency is declared in pyproject.
    OpenAI = None  # type: ignore[assignment]


CODE_BLOCK_RE = re.compile(r"```(?:python)?\s*(.*?)```", re.DOTALL | re.IGNORECASE)


def _shorten(text: str, limit: int = 500) -> str:
    normalized = text.strip()
    if len(normalized) <= limit:
        return normalized
    return normalized[: limit - 3] + "..."


def _extract_python_code(response_text: str) -> str:
    match = CODE_BLOCK_RE.search(response_text)
    if match:
        return match.group(1).strip()
    return response_text.strip()


def _unified_diff(before: str, after: str) -> str:
    diff = difflib.unified_diff(
        before.splitlines(),
        after.splitlines(),
        fromfile="bug.py(before)",
        tofile="bug.py(after)",
        lineterm="",
    )
    return "\n".join(diff)


@dataclass
class ModelCallResult:
    text: str
    usage: dict[str, Any]


class BaseDebugAgent:
    def __init__(
        self,
        model: str | None = None,
        api_key: str | None = None,
        client: Any | None = None,
    ) -> None:
        load_local_env()
        self.model = model or os.getenv("OPENAI_MODEL")
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self._client = client

    def _ensure_client(self) -> Any:
        if self._client is not None:
            return self._client
        if OpenAI is None:
            raise RuntimeError("openai package is not installed")
        if not self.api_key:
            raise RuntimeError("OPENAI_API_KEY is required for model calls")
        self._client = OpenAI(api_key=self.api_key)
        return self._client

    def _build_prompt(
        self,
        strategy: str,
        bug_code: str,
        tests_code: str,
        traceback_text: str,
    ) -> str:
        strict_clause = ""
        if strategy == "traceback-first-strict":
            strict_clause = (
                "You must only edit lines that are directly related to the failing traceback."
            )
        elif strategy == "minimal-edit":
            strict_clause = (
                "You must minimize edits and preserve existing structure as much as possible."
            )

        return (
            "You are debugging a Python script.\n"
            "Return ONLY the full corrected contents of bug.py inside one Python code block.\n"
            "Do not explain.\n"
            f"{strict_clause}\n\n"
            "Current bug.py:\n"
            f"```python\n{bug_code}\n```\n\n"
            "tests.py:\n"
            f"```python\n{tests_code}\n```\n\n"
            "Latest pytest failure output:\n"
            f"```\n{traceback_text}\n```\n"
        )

    def _call_model(self, prompt: str, max_tokens: int) -> ModelCallResult:
        if not self.model:
            raise RuntimeError("OPENAI_MODEL is required for model calls")
        client = self._ensure_client()
        completion = client.chat.completions.create(
            model=self.model,
            temperature=0,
            max_tokens=max_tokens,
            messages=[
                {
                    "role": "system",
                    "content": "You are an expert Python debugging assistant.",
                },
                {"role": "user", "content": prompt},
            ],
        )
        content = completion.choices[0].message.content or ""
        usage = getattr(completion, "usage", None)
        usage_dict = {
            "prompt_tokens": getattr(usage, "prompt_tokens", None),
            "completion_tokens": getattr(usage, "completion_tokens", None),
            "total_tokens": getattr(usage, "total_tokens", None),
        }
        return ModelCallResult(text=content, usage=usage_dict)

    def solve(self, task_path: Path, config: AgentConfig) -> tuple[str, list[TraceEvent]]:
        bug_path = task_path / "bug.py"
        tests_path = task_path / "tests.py"
        current_code = bug_path.read_text(encoding="utf-8")
        tests_code = tests_path.read_text(encoding="utf-8")

        trace: list[TraceEvent] = []
        llm_calls = 0

        initial_test = run_pytest(task_path, timeout_sec=config.step_timeout_sec)
        trace.append(
            TraceEvent(
                timestamp=utc_now_iso(),
                action="run_tests",
                input_summary="initial validation on buggy code",
                output_summary=_shorten(initial_test.traceback_text),
                diff="",
                traceback=initial_test.traceback_text,
                cost_estimate={},
                status="pass" if initial_test.passed else "fail",
            )
        )
        if initial_test.passed:
            return current_code, trace

        for _ in range(config.max_edits):
            if llm_calls >= config.max_llm_calls:
                trace.append(
                    TraceEvent(
                        timestamp=utc_now_iso(),
                        action="budget_check",
                        input_summary="llm call budget check",
                        output_summary="max_llm_calls reached",
                        diff="",
                        traceback=initial_test.traceback_text,
                        cost_estimate={"llm_calls": llm_calls},
                        status="limit_reached",
                    )
                )
                break

            prompt = self._build_prompt(
                strategy=config.strategy,
                bug_code=current_code,
                tests_code=tests_code,
                traceback_text=initial_test.traceback_text,
            )
            try:
                model_result = self._call_model(
                    prompt=prompt,
                    max_tokens=config.max_tokens_per_call,
                )
            except Exception as exc:
                trace.append(
                    TraceEvent(
                        timestamp=utc_now_iso(),
                        action="llm_call",
                        input_summary=_shorten(prompt),
                        output_summary=_shorten(str(exc)),
                        diff="",
                        traceback=initial_test.traceback_text,
                        cost_estimate={"llm_calls": llm_calls},
                        status="error",
                    )
                )
                break

            llm_calls += 1
            candidate_code = _extract_python_code(model_result.text)
            if not candidate_code:
                candidate_code = current_code
            diff_text = _unified_diff(current_code, candidate_code)

            trace.append(
                TraceEvent(
                    timestamp=utc_now_iso(),
                    action="llm_fix_proposal",
                    input_summary=_shorten(initial_test.traceback_text),
                    output_summary=_shorten(model_result.text),
                    diff=diff_text,
                    traceback=initial_test.traceback_text,
                    cost_estimate={
                        "llm_calls": llm_calls,
                        **model_result.usage,
                    },
                    status="ok",
                )
            )

            current_code = candidate_code
            bug_path.write_text(current_code + "\n", encoding="utf-8")

            rerun = run_pytest(task_path, timeout_sec=config.step_timeout_sec)
            trace.append(
                TraceEvent(
                    timestamp=utc_now_iso(),
                    action="run_tests",
                    input_summary="validation after candidate patch",
                    output_summary=_shorten(rerun.traceback_text),
                    diff="",
                    traceback=rerun.traceback_text,
                    cost_estimate={"llm_calls": llm_calls},
                    status="pass" if rerun.passed else "fail",
                )
            )
            initial_test = rerun
            if rerun.passed:
                break

        return current_code, trace
