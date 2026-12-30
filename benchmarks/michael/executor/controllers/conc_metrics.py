"""Concurrency-run metrics from the effort-proxy log (per request: t0, ttft, t_end, usage) and the /metrics sampler.
usage: conc_metrics.py ROOT_ALIAS MODEL START_ISO END_ISO  (files under files/conc-metrics). Prints one JSON object."""
import datetime as dt, glob, json, re, statistics as st, sys
from pathlib import Path
F = Path("/Users/mvh/.copilot/session-state/aedc6f27-7928-4104-92d4-6bd71919d020/files"); M = F / "conc-metrics"
OWNED = Path("/Users/mvh/.copilot/session-state/a45ee9a4-394e-4af7-afba-d8f78ae19672/files/local-mxc")
alias, model, start, end = sys.argv[1:5]
ts = lambda s: dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
t0, t1 = ts(start), ts(end)
reqs = [json.loads(l) for l in open(M / f"proxylog-{alias}.jsonl") if l.strip()]
reqs = [r for r in reqs if t0 - 5 <= r["t0"] <= t1 and r["status"] == 200]
u = lambda r, k: (r.get("usage") or {}).get(k) or 0
comp = sum(u(r, "completion_tokens") for r in reqs); prompt = sum(u(r, "prompt_tokens") for r in reqs)
cached = sum(((r.get("usage") or {}).get("prompt_tokens_details") or {}).get("cached_tokens") or 0 for r in reqs)
ttft = sorted(r["ttft"] for r in reqs if r["ttft"] is not None)
follow = sorted(r["ttft"] for r in reqs if r["ttft"] is not None and (((r.get("usage") or {}).get("prompt_tokens_details") or {}).get("cached_tokens") or 0) > 0)
rate = [u(r, "completion_tokens") / (r["t_end"] - r["t0"] - r["ttft"]) for r in reqs if r["ttft"] is not None and u(r, "completion_tokens") >= 64 and r["t_end"] - r["t0"] - r["ttft"] > 0.5]
pct = lambda a, p: a[min(len(a) - 1, int(p * len(a)))] if a else None
# Busy time: union of request intervals (any request in flight).
iv = sorted((r["t0"], r["t_end"]) for r in reqs); busy, cur = 0.0, None
for a, b in iv:
    if cur is None or a > cur[1]: busy += (cur[1] - cur[0]) if cur else 0; cur = [a, b]
    else: cur[1] = max(cur[1], b)
busy += (cur[1] - cur[0]) if cur else 0
# In-flight concurrency (time-weighted) from the proxy intervals, 1 s grid.
grid = range(int(t0), int(t1) + 1); inflight = [sum(1 for a, b in iv if a <= g < b) for g in grid]
outcomes = [json.loads(p.read_bytes()) for p in OWNED.glob(f"{alias}/*/repeat-1/{model}/outcome.json")]
secs = sorted(o["completionSeconds"] for o in outcomes if o.get("status") == "pass" and o.get("completionSeconds"))
act = sorted(o.get("activeSeconds") or 0 for o in outcomes)
print(json.dumps({"run": alias, "wallSeconds": round(t1 - t0), "pass": sum(o.get("status") == "pass" for o in outcomes), "graded": len(outcomes),
    "medianPassSeconds": round(st.median(secs), 1) if secs else None, "medianActiveSeconds": round(st.median(act), 1) if act else None,
    "requests": len(reqs), "completionTokens": comp, "promptTokens": prompt, "cachedPromptFraction": round(cached / prompt, 3) if prompt else None,
    "aggregateDecodeTokPerWallSecond": round(comp / (t1 - t0), 1), "aggregateDecodeTokPerBusySecond": round(comp / busy, 1) if busy else None,
    "perStreamDecodeMedian": round(st.median(rate), 1) if rate else None, "inflightMean": round(st.mean(inflight), 2), "inflightMax": max(inflight),
    "ttftMedian": round(st.median(ttft), 2) if ttft else None, "ttftP90": round(pct(ttft, .9), 2) if ttft else None,
    "followupTtftMedian": round(st.median(follow), 2) if follow else None, "followupTtftP90": round(pct(follow, .9), 2) if follow else None,
    "outputTokensPerTaskMean": round(comp / max(1, len(outcomes)))}, indent=1))
