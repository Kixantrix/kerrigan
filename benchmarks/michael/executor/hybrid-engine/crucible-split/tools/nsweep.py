"""N x MTP-depth sweep with sysfs busy % for both GPUs. Each point: one warm run (64 tokens), then a measured 512-token
conc_bench run under busy_sample.py. usage: nsweep.py URL LABEL [N:SPEC ...]  (SPEC '-' = server default, MTP-3)
Rows per verify pass = N x (1 + SPEC); the fused decode path covers <= 16 rows."""
import json, os, subprocess, sys, time
url, label = sys.argv[1], sys.argv[2]
points = sys.argv[3:] or ["1:-", "4:3", "5:2", "6:-", "8:1", "8:3", "8:0"]
M = "nemochonk-nano-95b-a7b-preview"
for pt in points:
    n, spec = pt.split(":"); env = dict(os.environ)
    env.pop("SPEC", None)
    if spec != "-": env["SPEC"] = spec
    subprocess.run(["python3", "conc_bench.py", url, M, n, "none", "64"], env=env, capture_output=True)
    subprocess.run(["python3", "busy_sample.py", "/tmp/busy.json", "--", "python3", "conc_bench.py", url, M, n, "none", "512"],
                   env=env, capture_output=True)
    b = json.load(open("/tmp/busy.json"))
    res = b.get("result") or b.get("stdout")
    if isinstance(res, str): res = json.loads(res.strip().splitlines()[-1])
    d = 3 if spec == "-" else int(spec)
    rec = {"label": label, "t": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "test": "nsweep", "n": int(n),
           "spec": spec, "rows": int(n) * (1 + d), "fused": int(n) * (1 + d) <= 16,
           "busy": {k: v for k, v in b.items() if k in ("r9700", "igpu", "r9700_mean", "igpu_mean", "mean")}, "result": res}
    open("hybrid/split-sweep.jsonl", "a").write(json.dumps(rec) + "\n")
    print(json.dumps({"n": n, "spec": spec, "rows": rec["rows"], "agg": res.get("aggregate_decode_tps") if res else None,
                      "per": res.get("per_stream_decode_tps") if res else None, "busy": rec["busy"]}), flush=True)
