"""Summarise the R9700-campaign BYOK run roots (one row per task attempt) into byok-results.json."""
import glob, json, os, statistics, sys

ROOT = sys.argv[1]
RUNS = sorted(glob.glob(os.path.join(ROOT, "mbr6-tune-byok-v30-*")) + [os.path.join(ROOT, "mbr3-byok-v30-glimmer-r9700-low")])
out = {}
for run in RUNS:
    rows = []
    for p in sorted(glob.glob(os.path.join(run, "*", "repeat-*", "*", "outcome.json"))):
        o = json.load(open(p))
        task = p.split(os.sep)[-4]
        att = None
        rep, model = p.split(os.sep)[-3], p.split(os.sep)[-2]
        ap = os.path.join(run, "attribution", task, rep, model, "attribution.json")
        if os.path.exists(ap):
            a = json.load(open(ap))
            att = {"cause": a.get("cause"), "judges": [v.get("cause") for v in a.get("verdicts", [])]}
        rows.append({"task": task, "status": o["status"], "completionSeconds": o.get("completionSeconds"),
                     "activeSeconds": round(o.get("activeSeconds") or 0, 1), "nativeStop": o.get("nativeStop"),
                     "counts": o.get("counts"), "attribution": att})
    if not rows:
        continue
    passed = [r for r in rows if r["status"] == "pass"]
    secs = [r["completionSeconds"] for r in passed if r["completionSeconds"] is not None]
    out[os.path.basename(run)] = {"pass": len(passed), "total": len(rows),
                                  "medianPassSeconds": statistics.median(secs) if secs else None,
                                  "sumActiveSeconds": round(sum(r["activeSeconds"] for r in rows)),
                                  "tasks": rows}
json.dump(out, open("byok-results.json", "w"), indent=1)
for k, v in out.items():
    print(k, f"{v['pass']}/{v['total']}", v["medianPassSeconds"], v["sumActiveSeconds"])
