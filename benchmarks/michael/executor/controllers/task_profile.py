"""Per-task agent profile from BYOK receipts: model calls, output (reasoning vs answer), tool calls, and the time split
(prefill = TTFT, decode = duration - TTFT, tool = broker tool execution, other = active - model - tool), per-stream decode.
usage: task_profile.py ROOT MODEL [OWNED]  -> JSON lines per task + a summary line"""
import json, glob, os, sys, statistics as st
root, model = sys.argv[1], sys.argv[2]
OWNED = sys.argv[3] if len(sys.argv) > 3 else "/Users/mvh/.copilot/session-state/a45ee9a4-394e-4af7-afba-d8f78ae19672/files/local-mxc"
rows = []
for d in sorted(glob.glob(f"{OWNED}/{root}/*/repeat-1/{model}")):
    task = d.split("/")[-3]
    try: t = json.load(open(f"{d}/receipt/terminal.json")); o = json.load(open(f"{d}/outcome.json"))
    except FileNotFoundError: continue
    us, treq, tdone = [], {}, {}
    for m in t["messages"]:
        e = m["message"].get("params", {}).get("event", {}); ty = e.get("type"); data = e.get("data") or {}
        if ty == "assistant.usage": us.append(data)
        elif ty == "external_tool.requested": treq[data.get("toolCallId")] = m["receivedMs"]
        elif ty == "tool.execution_complete": tdone[data.get("toolCallId")] = m["receivedMs"]
    calls = len(us); out = sum(u.get("outputTokens", 0) for u in us); rsn = sum(u.get("reasoningTokens", 0) or 0 for u in us)
    inp = sum(u.get("inputTokens", 0) for u in us)
    prefill = sum((u.get("timeToFirstTokenMs") or 0) for u in us) / 1000
    model_s = sum((u.get("duration") or 0) for u in us) / 1000
    decode = model_s - prefill
    tool = sum(tdone[k] - treq[k] for k in treq if k in tdone) / 1000
    active = t.get("activeSeconds") or 0
    big = max((u.get("outputTokens", 0) for u in us), default=0)
    rows.append({"task": task, "status": o.get("status"), "active": round(active), "calls": calls, "tools": len(treq),
                 "out": out, "reasoning": rsn, "answer": out - rsn, "input": inp, "maxCallOut": big,
                 "prefill_s": round(prefill), "decode_s": round(decode), "tool_s": round(tool), "other_s": round(active - model_s - tool),
                 "decode_tps": round(out / decode, 1) if decode > 1 else None})
for r in rows: print(json.dumps(r))
tot = lambda k: sum(r[k] for r in rows)
A = tot("active") or 1
print(json.dumps({"SUMMARY": root, "tasks": len(rows), "pass": sum(r["status"] == "pass" for r in rows),
  "active_sum_s": tot("active"), "share": {k: round(tot(k) / A, 3) for k in ("prefill_s", "decode_s", "tool_s", "other_s")},
  "out_sum": tot("out"), "reasoning_share": round(tot("reasoning") / max(1, tot("out")), 3), "out_mean": round(tot("out") / max(1, len(rows))),
  "calls_mean": round(tot("calls") / max(1, len(rows)), 1), "tools_mean": round(tot("tools") / max(1, len(rows)), 1),
  "decode_tps_median": st.median([r["decode_tps"] for r in rows if r["decode_tps"]]), "maxCallOut": max(r["maxCallOut"] for r in rows)}))
