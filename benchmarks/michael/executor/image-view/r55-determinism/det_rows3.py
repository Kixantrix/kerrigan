"""Diagnostic (curriculum request 2027-01-02): switch task on this host, reference x10 and base x5 via api.grade (same path as
browser_determinism), keeping the observed values of rows 0 and 6 and every run's browser events. Not a determinism receipt."""
import json, sys, tempfile, time
from pathlib import Path
from benchmarks.michael.replay_grader import api, specs
from benchmarks.michael.curriculum.browser_determinism import base
T = sys.argv[2] if len(sys.argv) > 2 else "airball-shared-switch-v3"; out = []
for phase, source, n in (("reference", specs.reference(T), 10), ("base", base(T), 5)):
    for i in range(n):
        t = time.monotonic()
        with tempfile.TemporaryDirectory(prefix="mb-diag-") as d:
            r = api.grade(source, Path(d) / "run", task=T)
        a = r["assertions"]
        out.append({"phase": phase, "run": i, "status": r["status"], "verdict": r["verdict"], "seconds": round(time.monotonic() - t, 1),
                    "failed": [x["original_id"] for x in a if not x["passed"]],
                    "failedObserved": {x["original_id"]: x["observed"] for x in a if not x["passed"]},
                    "row0": {"id": a[0]["original_id"], "passed": a[0]["passed"], "observed": a[0]["observed"]} if a else None,
                    "row6": {"id": a[6]["original_id"], "passed": a[6]["passed"], "observed": a[6]["observed"]} if len(a) > 6 else None,
                    "events": r.get("browser_events", [])})
        print(phase, i, r["status"], r["verdict"], out[-1]["seconds"], len(out[-1]["events"]), flush=True)
json.dump(out, open(sys.argv[1], "w"), indent=1)
