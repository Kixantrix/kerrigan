"""Per-task time split for native (Copilot CLI) trials, from the CLI's own event stream (receipt/terminal.json).

usage: time_split.py ROOT [MODEL] [--json OUT]
Per task: turns (model calls), tool calls and tool calls per turn, and the active time split into
  prefill/queue = sum of model-call TTFT (first token after the request; prompt reading + any queueing),
  decode        = sum of (model-call duration - TTFT),
  tools         = sum of tool.execution_start -> tool.execution_complete (broker action incl. sandboxed run),
  client        = active seconds - the three above (CLI loop, history/context handling, transport, gaps).
Token counts (input, cached, uncached = input - cached, output) are the CLI's assistant.usage per call.
"""
import json
import statistics
import sys
from pathlib import Path


def split(run):
    t = json.loads((run / "receipt/terminal.json").read_bytes())
    ttft = dur = tools = 0.0
    turns = 0
    inp = cached = out = 0
    open_tools, per_turn, current = {}, [], 0
    for row in t["messages"]:
        ev = row["message"].get("params", {}).get("event", {})
        ty, d, at = ev.get("type"), ev.get("data") or {}, row["receivedMs"]
        if ty == "model.model_call_success":
            turns += 1
            dur += (d.get("modelCallDurationMs") or 0) / 1000
            ttft += (d.get("ttftMs") or 0) / 1000
            if turns > 1:
                per_turn.append(current)
            current = 0
        elif ty == "assistant.usage":
            inp += d.get("inputTokens") or 0
            cached += d.get("cacheReadTokens") or 0
            out += d.get("outputTokens") or 0
        elif ty == "tool.execution_start":
            open_tools[d.get("toolCallId")] = at
            current += 1
        elif ty == "tool.execution_complete" and d.get("toolCallId") in open_tools:
            tools += (at - open_tools.pop(d.get("toolCallId"))) / 1000
    per_turn.append(current)
    active = t.get("activeSeconds") or 0
    decode = max(0.0, dur - ttft)
    return {"activeS": round(active, 1), "turns": turns, "toolCalls": sum(per_turn),
            "maxToolCallsPerTurn": max(per_turn) if per_turn else 0,
            "meanToolCallsPerTurn": round(sum(per_turn) / len(per_turn), 2) if per_turn else 0,
            "prefillQueueS": round(ttft, 1), "decodeS": round(decode, 1), "toolsS": round(tools, 1),
            "clientS": round(max(0.0, active - dur - tools), 1),
            "inputTokens": inp, "cachedTokens": cached, "uncachedTokens": inp - cached, "outputTokens": out,
            "decodeTokPerSec": round(out / decode, 1) if decode else None,
            "uncachedPrefillTokPerSec": round((inp - cached) / ttft, 1) if ttft else None,
            "stopReason": t.get("stopReason")}


def main():
    root = Path(sys.argv[1])
    model = next((a for a in sys.argv[2:] if not a.startswith("--")), None)
    rows = {}
    for run in sorted(root.glob("*/repeat-1/*")):
        if not (run / "receipt/terminal.json").exists() or (model and run.name != model):
            continue
        rows[run.parent.parent.name] = split(run)
    keys = ("prefillQueueS", "decodeS", "toolsS", "clientS")
    total = {k: round(sum(r[k] for r in rows.values()), 1) for k in keys + ("activeS",)}
    share = {k: round(100 * total[k] / total["activeS"], 1) if total["activeS"] else None for k in keys}
    out = {"tasks": rows, "total": total, "sharePercent": share,
           "medianTurns": statistics.median(r["turns"] for r in rows.values()) if rows else None,
           "medianToolCallsPerTurn": statistics.median(r["meanToolCallsPerTurn"] for r in rows.values()) if rows else None}
    if "--json" in sys.argv:
        Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    for name, r in rows.items():
        print(f"{name[:34]:34} active {r['activeS']:7.1f}s turns {r['turns']:3d} calls {r['toolCalls']:3d} "
              f"prefill {r['prefillQueueS']:6.1f} decode {r['decodeS']:6.1f} tools {r['toolsS']:5.1f} client {r['clientS']:5.1f}")
    print("total", total, "share%", share)


if __name__ == "__main__":
    main()
