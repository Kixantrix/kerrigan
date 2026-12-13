"""Consume Harbor's own task checks (harbor-framework/harbor v0.28.0).

- ``harbor check PATH`` runs an LLM rubric agent per task and writes ``<jobs>/<job>/check_report.json``:
  ``{"results": [{"task_name", "checks": {criterion: {"outcome": pass|fail|not_applicable,
  "explanation"}}, "cost_usd", "error"}]}`` (src/harbor/cli/quality_checker/models.py).
- ``harbor lint --json TASK`` is static: ``[{"rule", "path", "message", "line", "column"}]``
  (src/harbor/lint/models.py).

Failed criteria are mapped onto Me-bench finding kinds; the rest are kept as non-blocking hygiene notes.
"""

from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path

CHECK_KINDS = {
    "behavior_in_task_description": "overspecified_test",  # tests check behaviour the instruction doesn't describe
    "file_reference_mentioned": "overspecified_test",
    "structured_data_schema": "overspecified_test",
    "behavior_in_tests": "untested_requirement",
    "anti_cheating_measures": "leakage",
    "tests_or_solution_in_image": "leakage",
    "hardcoded_solution": "leakage",
}
LINT_KINDS = {"agent-image-test-leak": "leakage"}
# Me-bench mined tasks verify in the agent's environment by design (shared mode); not a finding.
LINT_EXPECTED = ("shared-verifier",)


def check_command(harbor: str, task_dir: Path, jobs_dir: Path, job: str, *, agent: str | None = None,
                  model: str | None = None, rubric: str | None = None, environment: str = "docker") -> list[str]:
    cmd = [harbor, "check", str(task_dir), "-o", str(jobs_dir), "--job-name", job, "-e", environment, "-q"]
    if agent:
        cmd += ["-a", agent]
    if model:
        cmd += ["-m", model]
    if rubric:
        cmd += ["-r", rubric]
    return cmd


def run_check(harbor: str, task_dir: Path, jobs_dir: Path, timeout: int = 1800, **kwargs) -> dict:
    job = f"{Path(task_dir).name}__check__{int(time.time() * 1000)}"
    proc = subprocess.run(check_command(harbor, task_dir, jobs_dir, job, **kwargs), capture_output=True,
                          text=True, timeout=timeout)
    report = Path(jobs_dir) / job / "check_report.json"
    if not report.exists():
        return {"results": [{"error": f"no check_report.json (exit {proc.returncode}): {proc.stderr[-600:]}"}]}
    return json.loads(report.read_text())


def audit_from_check(report: dict, *, family: str, model: str | None) -> dict:
    """One ``harbor check`` report (single task) as an audit entry for ``audit.decide``."""
    results = report.get("results") or [{"error": "empty check report"}]
    result = results[0]
    source = f"harbor-check:{model or 'default'}"
    if result.get("error"):
        return {"source": source, "family": family, "error": result["error"]}
    findings, hygiene = [], []
    for name, check in sorted((result.get("checks") or {}).items()):
        if check.get("outcome") != "fail":
            continue
        entry = {"citation": f"harbor check: {name}", "detail": check.get("explanation", "")}
        if name in CHECK_KINDS:
            findings.append({"kind": CHECK_KINDS[name], **entry})
        else:
            hygiene.append({"kind": "hygiene", **entry})
    return {"source": source, "family": family, "findings": findings, "hygiene": hygiene,
            "cost_usd": result.get("cost_usd")}


def run_lint(harbor: str, task_dir: Path, timeout: int = 120) -> list[dict] | dict:
    cmd = [harbor, "lint", "--json", str(task_dir)]
    for rule in LINT_EXPECTED:
        cmd += ["--ignore", rule]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        return {"error": f"harbor not found: {harbor}"}
    if proc.returncode == 2:
        return {"error": proc.stderr[-600:]}
    return json.loads(proc.stdout or "[]")


def findings_from_lint(lint: list[dict]) -> tuple[list[dict], list[dict]]:
    """(deterministic findings, hygiene notes) from ``harbor lint --json`` output."""
    findings, hygiene = [], []
    for item in lint:
        entry = {"citation": f"harbor lint: {item.get('rule')} {item.get('path', '')}".strip(),
                 "detail": item.get("message", "")}
        if item.get("rule") in LINT_KINDS:
            findings.append({"kind": LINT_KINDS[item["rule"]], **entry})
        elif item.get("rule") not in LINT_EXPECTED:
            hygiene.append({"kind": "hygiene", **entry})
    return findings, hygiene
