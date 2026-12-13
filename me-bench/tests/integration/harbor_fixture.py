"""Docker integration for AC-ME-002/003 on real Harbor containers (run by .github/workflows/me-bench.yml).

1. Build the fixture repo (same history as the unit tests).
2. ``me-bench mine --executor harbor``: every emitted task must pass ``harbor run -a nop`` (fail) and
   ``-a oracle`` (pass) in Docker, and the rest must be rejected with the expected reasons.
3. ``me-bench admit --no-models``: mechanical evidence is reused and ``harbor lint`` runs on every task.
4. If ANTHROPIC_API_KEY is set, ``harbor check`` runs on one task and its report is mapped to findings.

Never run this on a machine with live benchmark windows: it starts Docker containers.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from conftest import build_fixture_repo  # noqa: E402

from mebench import admit, cli, harbor_checks, receipts  # noqa: E402

EXPECTED_REJECTIONS = {2: "no_test_change", 3: "no_source_change", 4: "base_passes", 5: "oracle_fails"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--harbor", default="harbor")
    args = parser.parse_args()
    shutil.rmtree(args.work, ignore_errors=True)
    args.work.mkdir(parents=True)
    repo = build_fixture_repo(args.work)
    tasks, jobs = args.work / "tasks", args.work / "jobs"
    failures = []

    code = cli.main(["mine", str(repo), "--out", str(tasks), "--repo-name", "acme/calc", "--held-out", "0",
                     "--executor", "harbor", "--harbor", args.harbor, "--jobs-dir", str(jobs)])
    report = json.loads((tasks / "mining-report.json").read_text())
    emitted = sorted(r["pr"] for r in report["emitted"])
    rejected = {r["pr"]: r["reason"] for r in report["rejected"]}
    if code or emitted != [1, 6]:
        failures.append(f"mine: exit {code}, emitted {emitted}, errors {report['errors']}")
    if rejected != EXPECTED_REJECTIONS:
        failures.append(f"mine: rejections {rejected} != {EXPECTED_REJECTIONS}")

    code = cli.main(["admit", str(tasks), "--no-models", "--executor", "harbor", "--harbor", args.harbor,
                     "--jobs-dir", str(jobs)])
    summary = {"mining": report, "admission": {}}
    for task in admit.task_dirs([tasks]):
        receipt = receipts.current(task)
        summary["admission"][task.name] = receipt
        if not receipt or not receipt["mechanical"].get("passed"):
            failures.append(f"admit: {task.name} mechanical gate not passed")
        lint = receipt.get("harbor_lint") if receipt else None
        if not lint or "error" in lint:
            failures.append(f"admit: harbor lint did not run on {task.name}: {lint}")
        elif lint["findings"]:
            failures.append(f"admit: {task.name} has lint leakage findings {lint['findings']}")

    if os.environ.get("ANTHROPIC_API_KEY") and (tasks / "calc-pr1").exists():
        check = harbor_checks.run_check(args.harbor, tasks / "calc-pr1", jobs)
        entry = harbor_checks.audit_from_check(check, family="anthropic", model=None)
        summary["harbor_check"] = {"report": check, "audit": entry}
        if "error" in entry:
            failures.append(f"harbor check: {entry['error']}")
    else:
        summary["harbor_check"] = "skipped: ANTHROPIC_API_KEY not set"

    (args.work / "integration-summary.json").write_text(json.dumps(summary, indent=1, default=str) + "\n")
    for failure in failures:
        print(f"::error::{failure}")
    print("harbor integration:", "FAILED" if failures else "passed", f"(check: {summary['harbor_check'] if isinstance(summary['harbor_check'], str) else 'ran'})")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
