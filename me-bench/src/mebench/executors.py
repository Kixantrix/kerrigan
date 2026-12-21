"""Run a Harbor task with Harbor's built-in ``oracle`` (applies the solution) or ``nop`` (does nothing) agent.

These runs are the mechanical admission gates: the oracle must pass and the base (nop) must fail.

- ``HarborExecutor`` shells out to ``harbor run`` in a container sandbox. Adapted from Michael Bench
  ``benchmarks/michael/curriculum/anchors_provision.py::harbor_run`` (Kerrigan, MIT).
- ``HostExecutor`` runs the scripts directly on this machine. It executes repository code on the
  host without a sandbox, so it is only for trusted fixtures and tests (``--executor host-unsafe``).
"""

from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import subprocess
import tarfile
import tempfile
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Protocol


@dataclass
class Trial:
    agent: str
    reward: float | None
    seconds: float
    error: str | None = None

    @property
    def passed(self) -> bool:
        return self.error is None and self.reward == 1.0

    def to_dict(self) -> dict:
        return asdict(self)


class Executor(Protocol):
    name: str

    def run(self, task_dir: Path, agent: str) -> Trial: ...


def _stamp(value: str) -> dt.datetime:
    return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))


def parse_harbor_result(result: dict, agent: str, wall: float) -> Trial:
    reward = ((result.get("verifier_result") or {}).get("rewards") or {}).get("reward")
    seconds = wall
    if result.get("started_at") and result.get("finished_at"):
        seconds = round((_stamp(result["finished_at"]) - _stamp(result["started_at"])).total_seconds(), 1)
    error = None
    if result.get("exception_info"):
        info = result["exception_info"]
        error = f"{info.get('exception_type')}: {str(info.get('exception_message'))[:800]}"
    return Trial(agent=agent, reward=None if reward is None else float(reward), seconds=seconds, error=error)


@dataclass
class HarborExecutor:
    harbor: str = "harbor"
    environment: str = "docker"
    jobs_dir: Path = Path(".mebench/jobs")
    timeout: int = 1800
    name: str = "harbor"

    def command(self, task_dir: Path, agent: str, job: str) -> list[str]:
        return [self.harbor, "run", "-p", str(task_dir), "-a", agent, "-e", self.environment, "-n", "1",
                "-o", str(self.jobs_dir), "--job-name", job, "-y", "-q"]

    def run(self, task_dir: Path, agent: str) -> Trial:
        job = f"{Path(task_dir).name}__{agent}__{int(time.time() * 1000)}"
        started = time.monotonic()
        try:
            proc = subprocess.run(self.command(task_dir, agent, job), capture_output=True, text=True,
                                  timeout=self.timeout)
            tail = (proc.stdout + proc.stderr)[-1500:]
        except subprocess.TimeoutExpired:
            tail = f"harbor run timed out after {self.timeout}s"
        except FileNotFoundError:
            return Trial(agent, None, 0.0, f"harbor not found: {self.harbor}")
        wall = round(time.monotonic() - started, 1)
        trials = sorted((Path(self.jobs_dir) / job).glob("*/result.json"))
        if not trials:
            return Trial(agent, None, wall, tail or "harbor produced no trial result")
        return parse_harbor_result(json.loads(trials[0].read_text()), agent, wall)


@dataclass
class HostExecutor:
    """UNSAFE: runs task scripts on the host. Trusted fixtures only."""

    timeout: int = 600
    name: str = "host-unsafe"

    def run(self, task_dir: Path, agent: str) -> Trial:
        task_dir = Path(task_dir)
        started = time.monotonic()
        with tempfile.TemporaryDirectory(prefix="mebench-host-") as tmp:
            root = Path(tmp)
            app, tests, logs = root / "app", root / "tests", root / "logs"
            app.mkdir()
            with tarfile.open(task_dir / "environment" / "repo.tar.gz") as tar:
                tar.extractall(app, filter="data")
            shutil.copytree(task_dir / "tests", tests)
            env = {**os.environ, "MEBENCH_APP": str(app), "MEBENCH_TESTS": str(tests),
                   "MEBENCH_LOGS": str(logs), "MEBENCH_SOLUTION": str(task_dir / "solution"),
                   "PYTHONDONTWRITEBYTECODE": "1"}
            try:
                if agent == "oracle":
                    solve = subprocess.run(["bash", str(task_dir / "solution" / "solve.sh")], env=env,
                                           capture_output=True, text=True, timeout=self.timeout)
                    if solve.returncode:
                        return Trial(agent, 0.0, round(time.monotonic() - started, 1),
                                     f"solve.sh failed: {solve.stderr[-600:]}")
                elif agent != "nop":
                    raise ValueError(f"host executor supports only oracle and nop, not {agent!r}")
                subprocess.run(["bash", str(tests / "test.sh")], env=env, cwd=app, capture_output=True,
                               timeout=self.timeout)
            except subprocess.TimeoutExpired:
                return Trial(agent, None, round(time.monotonic() - started, 1), "timed out")
            reward_file = logs / "verifier" / "reward.txt"
            reward = float(reward_file.read_text().strip()) if reward_file.exists() else None
            error = None if reward is not None else "verifier wrote no reward"
            return Trial(agent, reward, round(time.monotonic() - started, 1), error)


def make(kind: str, **kwargs) -> Executor:
    if kind == "harbor":
        return HarborExecutor(**{k: v for k, v in kwargs.items() if v is not None})
    if kind == "host-unsafe":
        return HostExecutor()
    raise ValueError(f"unknown executor {kind!r}")


@dataclass
class Mechanical:
    """Result of the mechanical admission gate."""

    base: Trial
    oracle: list[Trial]

    @property
    def environment_error(self) -> str | None:
        for trial in [self.base, *self.oracle]:
            if trial.error and not (trial.agent == "oracle" and trial.error.startswith("solve.sh failed")):
                return f"{trial.agent}: {trial.error}"
        return None

    @property
    def reasons(self) -> list[str]:
        reasons = []
        if self.base.reward is not None and self.base.reward >= 1.0:
            reasons.append("base_passes")
        passes = [t.passed for t in self.oracle]
        if not any(passes):
            reasons.append("oracle_fails")
        elif not all(passes):
            reasons.append("flaky")
        return reasons

    def to_dict(self) -> dict:
        return {"base": self.base.to_dict(), "oracle": [t.to_dict() for t in self.oracle],
                "environment_error": self.environment_error, "reasons": self.reasons,
                "passed": self.environment_error is None and not self.reasons}


def mechanical(executor: Executor, task_dir: Path, repeats: int = 2) -> Mechanical:
    base = executor.run(task_dir, "nop")
    oracle = [executor.run(task_dir, "oracle") for _ in range(max(1, repeats))]
    return Mechanical(base=base, oracle=oracle)
