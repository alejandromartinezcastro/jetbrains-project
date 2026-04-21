from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import subprocess
import sys


@dataclass
class TestRunResult:
    passed: bool
    stdout: str
    stderr: str
    return_code: int
    timed_out: bool

    @property
    def traceback_text(self) -> str:
        combined = "\n".join(part for part in (self.stdout, self.stderr) if part).strip()
        return combined


def run_pytest(task_dir: Path, timeout_sec: int) -> TestRunResult:
    command = [sys.executable, "-m", "pytest", "-q", "tests.py"]
    try:
        completed = subprocess.run(
            command,
            cwd=str(task_dir),
            capture_output=True,
            text=True,
            timeout=timeout_sec,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout if isinstance(exc.stdout, str) else ""
        stderr = exc.stderr if isinstance(exc.stderr, str) else ""
        return TestRunResult(
            passed=False,
            stdout=stdout,
            stderr=stderr + "\n[timeout]",
            return_code=124,
            timed_out=True,
        )

    return TestRunResult(
        passed=completed.returncode == 0,
        stdout=completed.stdout,
        stderr=completed.stderr,
        return_code=completed.returncode,
        timed_out=False,
    )
