"""rocprofv3 trace -> per-device busy fraction and top kernels over the steady decode window. usage: prof_analyze.py DIR [WINDOW_S]"""
import csv, json, sys, collections, re
d = sys.argv[1]; win = float(sys.argv[2]) if len(sys.argv) > 2 else 4.0
agents = {}
for r in csv.DictReader(open(f"{d}/run_agent_info.csv")):
    agents["Agent " + r["Node_Id"]] = (list(r.values())[-3], r.get("Agent_Type"))
ks = list(csv.DictReader(open(f"{d}/run_kernel_trace.csv")))
cols = ks[0].keys()
aid = "Agent_Id" if "Agent_Id" in cols else [c for c in cols if "Agent" in c][0]
end = max(int(k["End_Timestamp"]) for k in ks); t1 = end - int(0.3e9); t0 = t1 - int(win * 1e9)
by = collections.defaultdict(list)
for k in ks:
    s, e = int(k["Start_Timestamp"]), int(k["End_Timestamp"])
    if e < t0 or s > t1: continue
    by[k[aid]].append((max(s, t0), min(e, t1), k["Kernel_Name"]))
out = {"window_s": win, "agents": {}}
for a, iv in by.items():
    iv.sort(); busy = 0; cs, ce = None, None; gaps = []
    for s, e, _ in iv:
        if cs is None: cs, ce = s, e
        elif s > ce: busy += ce - cs; gaps.append(s - ce); cs, ce = s, e
        else: ce = max(ce, e)
    busy += ce - cs
    tot = collections.Counter(); cnt = collections.Counter()
    for s, e, n in iv:
        short = re.sub(r"\(.*", "", n); short = re.sub(r"<.*", "", short).split("::")[-1][:60]
        tot[short] += e - s; cnt[short] += 1
    g = sorted(gaps)
    out["agents"][a] = {"name": agents.get(a), "kernels": len(iv), "busy_frac": round(busy / (t1 - t0), 3),
        "idle_ms_per_s": round((t1 - t0 - busy) / 1e6 / win, 1), "gaps_n": len(g),
        "gap_p50_us": round(g[len(g)//2] / 1e3, 1) if g else 0, "gap_p95_us": round(g[int(len(g)*.95)] / 1e3, 1) if g else 0,
        "top": [(n, round(t / 1e6 / win, 1), cnt[n]) for n, t in tot.most_common(14)]}
print(json.dumps(out, indent=1))
