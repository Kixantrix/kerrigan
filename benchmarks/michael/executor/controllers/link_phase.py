"""Split 1 Hz thunderbolt0 telemetry into model-call phases (prefill = call start..TTFT, decode = TTFT..end, other)
using native terminal.json model.model_call_success events (timestamp = call end). Usage:
link_phase.py ROOT MODEL CEILING_GBPS TSV [TSV...]  -> JSON on stdout."""
import datetime
import json
import sys
from pathlib import Path


def windows(root, model):
    out = []
    for term in Path(root).glob(f"**/{model}/receipt/terminal.json"):
        for row in json.loads(term.read_bytes())["messages"]:
            ev = row["message"].get("params", {}).get("event", {})
            if ev.get("type") != "model.model_call_success":
                continue
            end = datetime.datetime.fromisoformat(ev["timestamp"].replace("Z", "+00:00")).timestamp()
            d = ev["data"]
            start = end - d["modelCallDurationMs"] / 1000
            out.append((start, start + (d.get("ttftMs") or 0) / 1000, end))
    return sorted(out)


def phase(ts, wins):
    for start, first, end in wins:
        if start <= ts < first:
            return "prefill"
        if first <= ts < end:
            return "decode"
    return "other"


def main():
    root, model, ceiling, *tsvs = sys.argv[1:]
    ceiling = float(ceiling)
    wins = windows(root, model)
    lo, hi = wins[0][0], wins[-1][2]
    report = {"modelCalls": len(wins), "ceilingGbpsPerDirection": ceiling, "hosts": {}}
    for tsv in tsvs:
        rows = [list(map(float, [x if x != "NA" else "nan" for x in line.split()])) for line in open(tsv) if line.strip()]
        stats = {}
        for a, b in zip(rows, rows[1:]):
            dt = b[0] - a[0]
            if dt <= 0 or not (lo <= b[0] <= hi):
                continue
            rx, tx = (b[1] - a[1]) * 8 / dt / 1e9, (b[2] - a[2]) * 8 / dt / 1e9
            p = stats.setdefault(phase(b[0], wins), {"n": 0, "rx": 0.0, "tx": 0.0, "peakRx": 0.0, "peakTx": 0.0,
                                                    "errors": 0, "drops": 0, "retrans": 0})
            p["n"] += 1
            p["rx"] += rx
            p["tx"] += tx
            p["peakRx"], p["peakTx"] = max(p["peakRx"], rx), max(p["peakTx"], tx)
            p["errors"] += int(b[3] - a[3] + b[4] - a[4])
            p["drops"] += int(b[5] - a[5] + b[6] - a[6])
            p["retrans"] += int(b[7] - a[7]) if b[7] == b[7] and a[7] == a[7] else 0
        for p in stats.values():
            p["meanRxGbps"], p["meanTxGbps"] = round(p.pop("rx") / p["n"], 4), round(p.pop("tx") / p["n"], 4)
            p["peakRxGbps"], p["peakTxGbps"] = round(p.pop("peakRx"), 3), round(p.pop("peakTx"), 3)
            p["peakUtilPct"] = round(100 * max(p["peakRxGbps"], p["peakTxGbps"]) / ceiling, 1)
            p["meanUtilPct"] = round(100 * max(p["meanRxGbps"], p["meanTxGbps"]) / ceiling, 2)
        report["hosts"][Path(tsv).name] = stats
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
