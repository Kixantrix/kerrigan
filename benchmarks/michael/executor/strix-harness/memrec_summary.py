"""Summarise an mb_memrec.py JSONL: harness slice memory (peak/p95/median, anon), CPU cores used, PSI, disk, host headroom,
GPU memory, inference-server memory, and the top child-cgroup peaks (trials, grader containers)."""
import json, statistics as st, sys
rs = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
G = 2 ** 30
cur = sorted(r["slice"]["cur"] for r in rs)
cpu = sorted((b["slice"]["cpu_usec"] - a["slice"]["cpu_usec"]) / 1e6 / (b["t"] - a["t"]) for a, b in zip(rs, rs[1:]) if b["t"] > a["t"])
q = lambda a, p: a[min(len(a) - 1, int(p * len(a)))]
ch = {}
for r in rs:
    for k, v in r["children"].items():
        ch[k] = max(ch.get(k, 0), v["peak"])
out = {"samples": len(rs), "seconds": round(rs[-1]["t"] - rs[0]["t"]),
       "slicePeakGiB": round(max(r["slice"]["peak"] for r in rs) / G, 2), "sliceP95GiB": round(q(cur, .95) / G, 2),
       "sliceMedianGiB": round(st.median(cur) / G, 2), "anonMaxGiB": round(max(r["slice"]["anon"] or 0 for r in rs) / G, 2),
       "fileMaxGiB": round(max(r["slice"]["file"] or 0 for r in rs) / G, 2),
       "psiSomeAvg10Max": max(r["slice"]["psi"]["some"]["avg10"] for r in rs),
       "cpuCoresMean": round(st.mean(cpu), 2), "cpuCoresP95": round(q(cpu, .95), 2), "cpuCoresMax": round(cpu[-1], 2),
       "pidsMax": max(r["slice"]["pids"] for r in rs),
       "loopUsedGiB": round(rs[-1]["disk"]["loop_used"] / G, 2), "rootFreeMinGiB": round(min(r["disk"]["root_free"] for r in rs) / G),
       "hostMemAvailableMinGiB": round(min(r["host"]["MemAvailable"] for r in rs) / G, 1),
       "gpuGiB": {k: {m: round(v / G, 1) for m, v in d.items()} for k, d in rs[-1]["gpu"].items()},
       "servers": {k: {m: round((v or 0) / G, 2) for m, v in d.items()} for k, d in rs[-1]["servers"].items()},
       "topChildrenMiB": {k.split("/")[-1][:70]: round(v / 2 ** 20) for k, v in sorted(ch.items(), key=lambda x: -x[1])[:6]}}
print(json.dumps(out, indent=1))
