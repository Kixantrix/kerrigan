"""Browser-grader determinism proof (coordinator ruling 2026-12-30): grade each browser task's reference N times and
its unchanged base M times on this host and require identical results.

    python -m benchmarks.michael.curriculum.browser_determinism [--oracle 10] [--base 5] [--out PATH] [TASK ...]

Identical means: every run graded (no grader-error, no ungraded), and per phase the same verdict, counts, failed rows
and observation digest. Retried grader faults and timeouts (report.browser_events) are listed per run. Exit 0 only
when every task is identical."""
import argparse
import hashlib
import json
import platform
import sys
import tempfile
import time
from pathlib import Path

from benchmarks.michael.replay_grader import api, specs
from benchmarks.michael.tasks import curriculum

TASKS = ["airball-shared-switch-v2", "airball-connect-previs-v2", "voxel-ring-occlusion-v3"]


def base(task):
    agent = curriculum.agent_files(task)
    return specs.bundle({path: agent[path] for path in specs.candidate_files(task)})


def run(task, source):
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="mb-det-") as directory:
        report = api.grade(source, Path(directory) / "run", task=task)
    return {"status": report["status"], "verdict": report["verdict"], "error": report.get("error"),
            "counts": report["counts"], "failed": [a["original_id"] for a in report["assertions"] if not a["passed"]],
            "observation_sha256": report.get("observation_sha256"), "image_id": report.get("image_id"),
            "browser": report.get("browser"), "events": report.get("browser_events", []),
            # Per-row digests pinpoint which probe differs when a run's observation digest does.
            "row_sha256": [hashlib.sha256(json.dumps(a["observed"], sort_keys=True).encode()).hexdigest()[:16]
                           for a in report["assertions"]],
            "seconds": round(time.monotonic() - started, 1)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tasks", nargs="*", default=TASKS)
    parser.add_argument("--oracle", type=int, default=10)
    parser.add_argument("--base", type=int, default=5)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    receipt = {"host": platform.node(), "machine": platform.machine(), "browser_arch": specs.browser_arch(),
               "policy_files_sha256": api.policy_files(args.tasks[0]), "tasks": {}}
    ok = True
    for task in args.tasks:
        result = {}
        for phase, source, count in (("reference", specs.reference(task), args.oracle), ("base", base(task), args.base)):
            runs = []
            for index in range(count):
                runs.append(run(task, source))
                print(task, phase, index, runs[-1]["status"], runs[-1]["verdict"], len(runs[-1]["failed"]),
                      runs[-1]["seconds"], "events", len(runs[-1]["events"]), flush=True)
            keys = {json.dumps([r["status"], r["verdict"], r["counts"], r["failed"], r["observation_sha256"]])
                    for r in runs}
            identical = len(keys) == 1 and all(r["status"] == "graded" for r in runs)
            differing = sorted({i for r in runs for i, (x, y) in enumerate(zip(r["row_sha256"], runs[0]["row_sha256"]))
                                if x != y})
            ok &= identical and runs[0]["verdict"] == ("pass" if phase == "reference" else "fail")
            result[phase] = {"runs": count, "identical": identical, "verdict": runs[0]["verdict"],
                             "failed": runs[0]["failed"], "observation_sha256": sorted({r["observation_sha256"] or ""
                                                                                       for r in runs}),
                             "events": sum(len(r["events"]) for r in runs),
                             "differing_rows": differing,
                             "seconds": [r["seconds"] for r in runs], "detail": runs}
        receipt["tasks"][task] = result
    receipt["deterministic"] = ok
    if args.out:
        args.out.write_text(json.dumps(receipt, indent=1) + "\n")
    print("deterministic", ok)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
