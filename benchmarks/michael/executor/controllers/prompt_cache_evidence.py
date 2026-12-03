"""Build benchmarks/michael/curriculum/MBR5-prompt-cache.json: Halogen SSD prompt-cache probe phases, cache-on vs
cache-off sweep comparison, and cache disk usage / write rate."""
import datetime, hashlib, json, sys
from pathlib import Path

S = Path("/Users/mvh/.copilot/session-state/a45ee9a4-394e-4af7-afba-d8f78ae19672/files/local-mxc")
R = S / "mbr5-cache-ai01-halogen-fn-4x256k"
h = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
ms = lambda iso: datetime.datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp()
PHASES = {"1-cold": "cold: first request after a clean restart (sync + drop_caches + compact), empty disk cache",
          "2-warm": "warm: identical repeat, same server process (served from the in-RAM prompt cache)",
          "3-restore-plain": "restore after a plain restart (no drop_caches; cache files may sit in page cache)",
          "4-restore-cold": "restore after a cold restart (sync + drop_caches + compact; cache files and the 47.7 GiB "
                            "lookup table evicted from page cache)"}
disk_keys = ("hits", "misses", "persisted", "records", "bytes", "restored_bytes", "restore_ms_total")
phases = []
for ph, label in PHASES.items():
    rows = []
    for d in (32768, 131072, 262144):
        a = json.loads((R / ph / f"d{d}" / "attempt-01.json").read_bytes())
        before = json.loads((R / ph / f"cache-before-{d}.json").read_bytes())
        after = json.loads((R / ph / f"cache-after-{d}.json").read_bytes())
        rows.append({"targetTokens": d, "promptTokens": (a.get("usage") or {}).get("prompt_tokens"),
                     "promptSha256": a["promptSha256"], "score": a["score"], "ttftSeconds": a["ttftSeconds"],
                     "prefillTokPerSec": a["prefillTokPerSec"], "decodeTokPerSec": a["decodeTokPerSec"],
                     "ramCacheHitDelta": after["hits"] - before["hits"],
                     "diskBefore": {k: before["disk"].get(k) for k in disk_keys},
                     "diskAfter": {k: after["disk"].get(k) for k in disk_keys},
                     "attemptSha256": h(R / ph / f"d{d}" / "attempt-01.json")})
    settled = json.loads((R / ph / "cache-settled.json").read_bytes())
    phases.append({"phase": ph, "label": label, "requests": rows,
                   "diskSettled": {k: settled["disk"].get(k) for k in disk_keys}})
samples = [json.loads(l) for l in (R / "disk-samples.jsonl").read_text().splitlines()]
ok = [s for s in samples if s.get("err") is None and s.get("sectorsWritten") is not None]


def window(t0, t1):
    w = [s for s in ok if t0 <= s["t"] <= t1]
    if len(w) < 2:
        return None
    rates = [(b["sectorsWritten"] - a["sectorsWritten"]) * 512 / (b["t"] - a["t"]) for a, b in zip(w, w[1:]) if b["t"] > a["t"]]
    return {"samples": len(w), "seconds": round(w[-1]["t"] - w[0]["t"], 1),
            "cacheBytesStart": w[0]["cacheBytes"], "cacheBytesEnd": w[-1]["cacheBytes"],
            "cacheGrowthBytes": (w[-1]["cacheBytes"] or 0) - (w[0]["cacheBytes"] or 0),
            "deviceBytesWritten": (w[-1]["sectorsWritten"] - w[0]["sectorsWritten"]) * 512,
            "meanWriteMBps": round((w[-1]["sectorsWritten"] - w[0]["sectorsWritten"]) * 512 / (w[-1]["t"] - w[0]["t"]) / 1e6, 2),
            "peak5sWriteMBps": round(max(rates) / 1e6, 1) if rates else None,
            "maxDirtyBytes": max(s.get("Dirty") or 0 for s in w)}


sweep = json.loads(Path("benchmarks/michael/curriculum/MBR5-concurrency-sweep.json").read_bytes())["servers"]
off = {l["streams"]: l for l in sweep["ai01-halogen-fn-4x256k"]["levels"]}
comparison = []
for l in sweep["ai01-hfn-ssd"]["levels"]:
    n, o = l["streams"], off[l["streams"]]
    root = S / l["root"]
    t0 = json.loads((root / "started.json").read_bytes())["atMs"] / 1000
    t1 = ms(json.loads((root / "execution-ended.json").read_bytes())["at"])
    delta = lambda k: round(100 * (l[k] - o[k]) / o[k], 1) if l.get(k) and o.get(k) else None
    comparison.append({"streams": n, "cacheOn": {k: l[k] for k in ("root", "pass", "fail", "unscored", "wallSeconds", "aggregateOutputTokPerSec", "medianDecodeTokPerSec", "medianPrefillTokPerSec", "energyJoules")},
                       "cacheOff": {k: o[k] for k in ("root", "pass", "fail", "unscored", "wallSeconds", "aggregateOutputTokPerSec", "medianDecodeTokPerSec", "medianPrefillTokPerSec", "energyJoules")},
                       "deltaPercent": {k: delta(k) for k in ("aggregateOutputTokPerSec", "medianDecodeTokPerSec", "medianPrefillTokPerSec", "wallSeconds")},
                       "disk": window(t0, t1)})
flags = [f"N={c['streams']}: {k} {v:+.1f}%" for c in comparison for k, v in c["deltaPercent"].items()
         if v is not None and ((k != "wallSeconds" and v < -10) or (k == "wallSeconds" and v > 10))]
out = {"kind": "prompt-cache", "schema_version": 1,
       "server": ("Halogen flash-server 0.21.0 on ai-01, Flash-Next default config 4 x 256K (CTX 262144, KV pool 1048576, 4 slots, "
                  "MAX_TOK 32768), SSD prompt cache ON: HALOGEN_CACHE_DIR=/cache -> /srv/cache/halogen-prompt-cache on nvme0n1 "
                  "(1.8 TB SN7100, ext4), HALOGEN_CACHE_DISK_GIB=200, writes behind the request; in-RAM prompt cache unchanged "
                  "(28 entries). Enabled 20:52:50Z after a clean restart; nothing else changed."),
       "method": ("(1) Same deterministic retrieval prompts (seed mb-cache-1; no shared prefix across depths) at 32K/128K/~240K, "
                  "T=0, thinking medium, max_tokens 8,192, concurrency 1, run in four phases: cold, warm repeat, after a plain "
                  "restart, after a cold restart; /cache counters snapshotted around every request; writes allowed to settle "
                  "before each restart. (2) The frozen 8-task sweep at N=1 and N=4 with the cache on, same client epoch (v24) "
                  "and settings as the cache-off default rows. (3) Cache-dir size (du) and nvme0n1 sectors written sampled "
                  "every 5 s over ssh (read-only); device writes include anything else on the root disk. Energy for the "
                  "probe phases unknown (not measured)."),
       "phases": phases, "sweepComparison": comparison, "throughputFlags": flags,
       "flagNote": ("UNCONFIRMED (coordinator: throughput within noise; SSD cache kept ON in the ai-01 standing config). Only the per-request median prefill rate at N=1 moved past 10%; aggregate output, per-agent decode and "
                    "pass counts are within about 6% at both levels, and N=4 prefill is -4.5%. Single run per level, so "
                    "run-to-run variance is unknown. Plausible cause, not proven: the cache's write-behind (peak ~208 MB/s "
                    "at N=1) shares the NVMe with lookup-table reads during prefill (the 47.7 GiB table has ~19 GiB of page "
                    "cache in this config). Both sweeps started after a clean restart with drop_caches.") if flags else "",
       "diskOverall": window(ok[0]["t"], ok[-1]["t"]),
       "diskSamplesSha256": h(R / "disk-samples.jsonl"), "diskSamplesErrors": len(samples) - len(ok)}
Path(sys.argv[1]).write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
print(json.dumps({"flags": flags, "comparison": [{**c["deltaPercent"], "disk": c["disk"]} for c in comparison], "overall": out["diskOverall"]}, indent=1))
