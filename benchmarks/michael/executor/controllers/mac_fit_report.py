"""Summarise a Mac fit-gate window: outcomes, request stats and the sampler's memory figures; prints JSON."""
import glob, json, sys
from pathlib import Path

S = Path("/Users/mvh/.copilot/session-state/a45ee9a4-394e-4af7-afba-d8f78ae19672/files/local-mxc")
A = sys.argv[1]; R = S / A; BASE = float(sys.argv[2]) if len(sys.argv) > 2 else 3.6e9
out = {"root": A, "outcomes": {}}
if (R / "finalized.json").exists():
    outcomes = json.loads((R / "finalized.json").read_bytes())["outcomes"]
else:  # grading deferred: executed records only (status awaiting-post-window-verification / ungraded)
    outcomes = [json.loads(p.read_bytes())["outcome"] for p in sorted(R.glob("executed-*.json"))]
    out["grading"] = "deferred"
for o in outcomes:
    t = glob.glob(str(R / "trials" / o["task"] / "repeat-1/*/receipt/terminal.json"))
    n = json.loads(Path(t[0]).read_bytes()) if t else {}
    ev = [e for e in n.get("localInference", {}).get("events", []) if e["type"] == "local_request_finished"]
    out["outcomes"][o["task"]] = {"status": o["status"], "stop": n.get("stopReason"), "requests": len(ev),
        "maxInputTokens": max([(e.get("usage") or {}).get("inputTokens") or 0 for e in ev] or [0]),
        "outputTokens": sum((e.get("usage") or {}).get("outputTokens") or 0 for e in ev),
        "requestWallSeconds": round(sum(e["wallMs"] for e in ev) / 1000)}
s = [json.loads(l) for l in open(S / f"{A}-fit" / "samples.jsonl") if '"err"' not in l]
g = lambda k: [x[k] for x in s if x.get(k) is not None]
sw = g("swapUsedBytes")
fp = max([x["systemWiredBytes"] - BASE + (x.get("physFootprint") or 0) for x in s if x.get("systemWiredBytes")] or [0])
out["memory"] = {"samples": len(s), "peakRssGB": round(max(g("rssBytes") or [0]) / 1e9, 2),
    "peakPhysFootprintGB": round(max(g("physFootprintPeak") or [0]) / 1e9, 2),
    "peakWiredGB": round(max(g("systemWiredBytes") or [0]) / 1e9, 2), "peakMappedCleanGB": round(max(g("mappedFileCleanBytes") or [0]) / 1e9, 2),
    "wiredDeltaPlusPhysGB": round(fp / 1e9, 2), "minFreePercent": min(g("freePercent") or [None]),
    "pressures": sorted(set(g("pressure"))), "swapFirstGB": round(sw[0] / 1e9, 2), "swapLastGB": round(sw[-1] / 1e9, 2),
    "swapMaxGB": round(max(sw) / 1e9, 2)}
m = out["memory"]; m["footprintGB"] = max(m["peakRssGB"], m["wiredDeltaPlusPhysGB"])
m["fitPass"] = m["footprintGB"] <= 32 and m["swapMaxGB"] - m["swapFirstGB"] < 0.05 and "critical" not in m["pressures"]
print(json.dumps(out, indent=1))
