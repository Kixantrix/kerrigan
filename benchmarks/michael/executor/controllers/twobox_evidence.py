"""Build benchmarks/michael/curriculum/MBR5-twobox-telemetry.json from the out-of-band 1 Hz two-box sampler."""
import datetime, hashlib, json, statistics, sys
from pathlib import Path

S = Path("/Users/mvh/.copilot/session-state/a45ee9a4-394e-4af7-afba-d8f78ae19672/files/local-mxc")
T = S / "mbr5-twobox-telemetry-ds4-q4"
iso = lambda s: datetime.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
mb = json.loads((S / "mbr5-microbench-twobox-ds4-q4/microbench.json").read_bytes())
pf = json.loads((S / "mbr5-pfdec-twobox-ds4-q4-n1/probe.json").read_bytes())
W = S / "mbr3-home-twobox-dsv4-ds4q4"
w0 = json.loads((W / "started.json").read_bytes())["atMs"] / 1000
w1 = iso(json.loads((W / "execution-ended.json").read_bytes())["at"])
PHASES = {"decode-microbench": (iso(mb["startedAt"]), iso(pf["startedAt"])),
          "prefill-decode-probe": (iso(pf["startedAt"]), w0), "task-window": (w0, w1)}
COLS = ("t", "rx", "tx", "rxErr", "rxDrop", "uW", "mC", "memKB", "rtt")


def load(box):
    rows = []
    for line in (T / f"{box}.tsv").read_text().splitlines():
        f = line.split()
        if len(f) == 9:
            rows.append({k: (None if v == "NA" else float(v)) for k, v in zip(COLS, f)})
    return rows


def summarise(rows, t0, t1):
    w = [r for r in rows if t0 <= r["t"] <= t1]
    if len(w) < 2:
        return None
    dt = [(b["t"] - a["t"]) for a, b in zip(w, w[1:])]
    energy = sum(a["uW"] / 1e6 * d for a, d in zip(w, dt))
    rate = lambda k: [(b[k] - a[k]) / d / 1e6 for a, b, d in zip(w, w[1:], dt) if d > 0]
    rtt = sorted(r["rtt"] for r in w if r["rtt"] is not None)
    q = lambda p: round(rtt[min(len(rtt) - 1, int(p * len(rtt)))], 3) if rtt else None
    return {"samples": len(w), "seconds": round(w[-1]["t"] - w[0]["t"], 1), "energyJoules": round(energy),
            "meanWatts": round(energy / (w[-1]["t"] - w[0]["t"]), 1), "maxWatts": round(max(r["uW"] for r in w) / 1e6, 1),
            "maxTempC": max(r["mC"] for r in w) / 1000, "minMemAvailableGiB": round(min(r["memKB"] for r in w) / 2**20, 1),
            "linkRxBytes": int(w[-1]["rx"] - w[0]["rx"]), "linkTxBytes": int(w[-1]["tx"] - w[0]["tx"]),
            "linkRxMeanMBps": round((w[-1]["rx"] - w[0]["rx"]) / (w[-1]["t"] - w[0]["t"]) / 1e6, 2),
            "linkRxPeakMBps": round(max(rate("rx")), 1), "linkTxPeakMBps": round(max(rate("tx")), 1),
            "rxErrorsDelta": int(w[-1]["rxErr"] - w[0]["rxErr"]), "rxDroppedDelta": int(w[-1]["rxDrop"] - w[0]["rxDrop"]),
            "rttMs": {"p50": q(0.5), "p95": q(0.95), "max": rtt[-1] if rtt else None, "missing": sum(r["rtt"] is None for r in w)}}


boxes = {b: load(b) for b in ("ai01", "ai02")}
out = {"kind": "twobox-telemetry", "schema_version": 1,
       "setup": ("ds4 pipeline: coordinator ai-02 (layers 0:21, HTTP) + worker ai-01 (layers 22:output), 32-bit activations "
                 "over USB4 thunderbolt0 (ai-01 10.44.0.1 <-> ai-02 10.44.0.2, MTU 65520, 40 Gb/s negotiated)."),
       "method": ("Out-of-band, read-only: one streaming ssh per box, 1 Hz: thunderbolt0 rx/tx bytes, rx_errors, rx_dropped; "
                  "amdgpu power1_average and temp1_input; MemAvailable; one ping to the peer over the link (measures the idle "
                  "path, not stalls inside sync-heavy decode). Energy = sum of power x sample interval per box (GPU package "
                  "only; host CPU/DRAM/NIC not included). Phase bounds from the run's own start/end records."),
       "phases": {}, "samplesSha256": {b: hashlib.sha256((T / f"{b}.tsv").read_bytes()).hexdigest() for b in boxes}}
for name, (t0, t1) in PHASES.items():
    per = {b: summarise(rows, t0, t1) for b, rows in boxes.items()}
    out["phases"][name] = {"start": t0, "end": t1, "boxes": per,
                           "bothBoxesEnergyJoules": sum(p["energyJoules"] for p in per.values() if p)}
Path(sys.argv[1]).write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
for n, p in out["phases"].items():
    print(n, p["bothBoxesEnergyJoules"], {b: {k: v[k] for k in ("meanWatts", "linkRxMeanMBps", "linkRxPeakMBps", "rxErrorsDelta", "rttMs")} for b, v in p["boxes"].items() if v})
