"""Overnight Mac Qwen4 quant chain: fit gates (131K + 262K) for each candidate as its download verifies, then the full 26
on every passing build (largest file first) at its largest passing context, then Q2_K_XL's remaining 18 tasks.
Grading is deferred (one batch afterwards). Every step is appended to chain.log; never blocks forever (bounded waits)."""
import json, subprocess, time
from pathlib import Path

F = Path("/Users/mvh/.copilot/session-state/aedc6f27-7928-4104-92d4-6bd71919d020/files"); C = F / "controllers"
S = Path("/Users/mvh/.copilot/session-state/a45ee9a4-394e-4af7-afba-d8f78ae19672/files/local-mxc")
M = Path.home() / "models/q4small"; LOG = F / "chain.log"
BUILDS = {  # key: (dir, shard-1 file, label)
    "q3kxl": ("UD-Q3_K_XL", "Qwen4-35B-A3B-UD-Q3_K_XL-00001-of-00002.gguf", "unsloth UD-Q3_K_XL"),
    "iq3m": ("S-IQ3_M", "Qwen4-35B-A3B-IQ3_M-00001-of-00002.gguf", "SolsticeAI IQ3_M"),
    "q3ks": ("S-Q3_K_S", "Qwen4-35B-A3B-Q3_K_S-00001-of-00002.gguf", "SolsticeAI Q3_K_S"),
    "iq3xxs": ("UD-IQ3_XXS", "Qwen4-35B-A3B-UD-IQ3_XXS-00001-of-00002.gguf", "unsloth UD-IQ3_XXS"),
    "iq2m": ("S-IQ2_M", "Qwen4-35B-A3B-IQ2_M-00001-of-00002.gguf", "SolsticeAI IQ2_M"),
    "q2xl": ("UD-Q2_K_XL", "Qwen4-35B-A3B-UD-Q2_K_XL-00001-of-00002.gguf", "unsloth UD-Q2_K_XL"),
    # 4-bit (user asked "what about the q4?"): Dec 4 files (verified vs HF then) + unsloth UD-Q4_K_M (downloaded 19:31Z)
    "q4kxl": ("../qwen4-35b", "Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf", "unsloth UD-Q4_K_XL"),
    "iq4xs": ("../qwen4-35b-xs", "Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf", "unsloth UD-IQ4_XS"),
    "q4km": ("UD-Q4_K_M", "Qwen4-35B-A3B-UD-Q4_K_M-00001-of-00002.gguf", "unsloth UD-Q4_K_M"),
}
VERIFIED_EARLIER = {"q4kxl", "iq4xs", "q2xl"}
ORDER = ["iq3xxs", "q3ks", "iq3m", "q3kxl", "iq2m", "q2xl"]  # q2xl: clean redo (earlier gates were co-resident)  # fit-gate in download order


def log(msg):
    with LOG.open("a") as f:
        f.write(time.strftime("%Y-%m-%dT%H:%M:%SZ ", time.gmtime()) + msg + "\n")


def sh(cmd, timeout):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
    return r.returncode, (r.stdout + r.stderr)[-2000:]


def sha_state(key):
    d, f, _ = BUILDS[key]
    text = (M / "sha.log").read_text() if (M / "sha.log").exists() else ""
    lines = [l.split() for l in text.splitlines()]
    # lines: "<timestamp> OK|BAD <dir> <file> <sha>"
    if any("BAD" in l[:2] and d in l for l in lines):
        return "bad"
    ok1 = any("OK" in l[:2] and d in l and f in l for l in lines)
    ok2 = d.startswith("UD-") or any("OK" in l[:2] and any(x.startswith("S-") for x in l) and "00002" in " ".join(l) for l in lines)
    return "ok" if ok1 and ok2 else ("done-missing" if "ALL_DONE" in text else "wait")


def wait_until(pred, seconds, step=30):
    end = time.time() + seconds
    while time.time() < end:
        if pred():
            return True
        time.sleep(step)
    return False


def serve(key, ctx):
    rc, out = sh(f"{M}/serve.sh start {key} {ctx}", 900)
    log(f"serve {key} {ctx} rc={rc} {out.strip().splitlines()[-1] if out.strip() else ''}")
    return rc == 0


def window(alias, tasks, ctx, key, hours, extra=""):
    d, f, label = BUILDS.get(key, ("UD-Q2_K_XL", "Qwen4-35B-A3B-UD-Q2_K_XL-00001-of-00002.gguf", "unsloth UD-Q2_K_XL"))
    ql = f"Qwen4-35B-A3B {label} GGUF ({d}/{f})"
    qd = f"Qwen4-35B-A3B {label} ({d}; sha256 verified by operator, ~/models/q4small/sha.log){extra}"
    rc, out = sh(f"{F}/mac_fit2.sh {alias} {tasks} {ctx} '{ql}' '{qd}' {hours} > {F}/{alias}.log 2>&1", hours * 3600 + 3600)
    log(f"window {alias} rc={rc}")


def memory_summary(samples_path, base=3.6e9):
    s = [json.loads(l) for l in open(samples_path) if '"err"' not in l]
    g = lambda k: [x[k] for x in s if x.get(k) is not None]
    sw = g("swapUsedBytes") or [0]
    fp = max([x["systemWiredBytes"] - base + (x.get("physFootprint") or 0) for x in s if x.get("systemWiredBytes")] or [0])
    m = {"samples": len(s), "peakRssGB": round(max(g("rssBytes") or [0]) / 1e9, 2),
         "peakPhysFootprintGB": round(max(g("physFootprintPeak") or [0]) / 1e9, 2),
         "peakWiredGB": round(max(g("systemWiredBytes") or [0]) / 1e9, 2),
         "wiredDeltaPlusPhysGB": round(fp / 1e9, 2), "minFreePercent": min(g("freePercent") or [None]),
         "pressures": sorted(set(g("pressure"))), "swapFirstGB": round(sw[0] / 1e9, 2), "swapMaxGB": round(max(sw) / 1e9, 2)}
    m["footprintGB"] = max(m["peakRssGB"], m["wiredDeltaPlusPhysGB"])
    m["fitPass"] = m["footprintGB"] <= 32 and m["swapMaxGB"] - m["swapFirstGB"] < 0.05 and "critical" not in m["pressures"]
    return m


def fit(key, ctx):
    """Synthetic fit gate (coordinator 2026-12-07): one long retrieval prompt (~0.91 x ctx tokens) forces the peak
    prefill compute buffer on top of the up-front KV allocation; 2 s memory sampler alongside; preflight first."""
    import mac_preflight
    root = S / f"mbr5-macfit-{key}-{ctx // 1024}k"
    if (root / "summary.json").exists():
        log(f"fit {root.name} reused"); return json.loads((root / "summary.json").read_text())["memory"]
    if not serve(key, ctx):
        return None
    pre = mac_preflight.preflight(8090)
    if pre["refusals"]:
        log(f"fit {root.name} refused by preflight: {pre['refusals']}"); return None
    root.mkdir(parents=True, exist_ok=True)
    stop = root / "STOP"; stop.unlink(missing_ok=True)
    sampler = subprocess.Popen(["python3", str(C / "mac_fit_sampler.py"), str(root / "samples.jsonl"), str(stop), "2400", "2"])
    time.sleep(6)
    rc, out = sh(f"/Users/mvh/.copilot/session-state/a45ee9a4-394e-4af7-afba-d8f78ae19672/files/local-mxc/validation-venv/bin/python "
                 f"{C}/context_depth_probe.py {root}/probe http://127.0.0.1:8090/v1 qwen4-35b-a3b --depths {ctx} "
                 f"--kinds retrieval --timeout 1800 --seed mb-macfit-1 --omit-effort", 2100)
    time.sleep(6); stop.touch(); sampler.wait(timeout=60)
    probe = [json.loads(l) for l in out.splitlines() if l.startswith("{")]
    mem = memory_summary(root / "samples.jsonl")
    (root / "summary.json").write_text(json.dumps({"build": key, "ctx": ctx, "preflight": pre, "probe": probe, "memory": mem}, indent=1))
    log(f"fit {root.name} footprint={mem['footprintGB']} physPeak={mem['peakPhysFootprintGB']} pass={mem['fitPass']} "
        f"swap={mem['swapFirstGB']}->{mem['swapMaxGB']} minFree={mem['minFreePercent']} {mem['pressures']} probe={probe[-1:] }")
    return mem


def main():
    log("chain start")
    # resume: never start a server swap while an earlier chain's window is still running
    busy = lambda: "mac_fit2.sh" in subprocess.run(["/bin/ps", "-axo", "command"], capture_output=True, text=True).stdout
    if not wait_until(lambda: not busy(), 4 * 3600, 30):
        log("abort: a previous window is still running"); return
    # 1. the running Q2_K_XL subset window (old wrapper) grades itself at its end; wait for it.
    wait_until(lambda: "mac_fit done" in (F / "mac-q2kxl-131k-s8.log").read_text(), 6 * 3600, 60)
    log("q2 subset done (graded by its own wrapper)")
    # Downloads move tens of GB through the page cache and tripped the swap guard (Q2 subset, kirkland at 19:15Z):
    # no window starts until the operator's download script reports ALL_DONE (bounded wait).
    wait_until(lambda: "ALL_DONE" in ((M / "sha.log").read_text() if (M / "sha.log").exists() else ""), 3 * 3600, 30)
    log("downloads ALL_DONE (or wait expired)")
    # User direction 2026-12-07: no other model server resident (Inkling MTPLX stopped by Local AI setup) and the
    # bench VM stopped during every Mac window; the default Colima VM is left alone.
    import mac_preflight
    others = lambda: [r for r in mac_preflight.preflight(8090)["refusals"] if not r.startswith("bench VM")
                      and not r.startswith("no target server")]
    if not wait_until(lambda: not others(), 3 * 3600, 60):
        log(f"abort: other model servers still resident: {others()}"); return
    rc, out = sh("/opt/homebrew/bin/colima stop -p mbench", 300)
    log(f"bench VM stopped rc={rc}")
    log("clean baseline " + json.dumps(mac_preflight.baseline()))
    size = lambda k: (M / BUILDS[k][0] / BUILDS[k][1]).stat().st_size
    wait_until(lambda: "Q4KM_DONE" in ((M / "sha.log").read_text() if (M / "sha.log").exists() else ""), 1800, 20)
    log("Q4_K_M download done (or 30 min wait expired)")
    keys = sorted([k for k in BUILDS if (sha_state(k) == "ok" or k in VERIFIED_EARLIER) and (M / BUILDS[k][0] / BUILDS[k][1]).exists()],
                  key=size, reverse=True)
    log(f"fit order (largest shard-1 first) {keys}")
    results, best, passed262 = {}, {}, False
    for key in keys:
        if passed262:  # same arch/flags, smaller resident core: implied pass; confirm with the startup footprint only
            ok = serve(key, 262144)
            results[key] = {"262144": "implied-pass (startup footprint logged by serve.sh)" if ok else "server failed"}
            if ok:
                best[key] = 262144
            continue
        m = fit(key, 262144)
        results[key] = {"262144": m}
        if m and m["fitPass"]:
            passed262, best[key] = True, 262144
            continue
        m = fit(key, 131072)
        results[key]["131072"] = m
        if m and m["fitPass"]:
            best[key] = 131072
    (F / "chain-fit.json").write_text(json.dumps(results, indent=1))
    passing = sorted(best.items(), key=lambda kc: -size(kc[0]))
    log(f"bench order {passing}")
    for key, ctx in passing:
        if serve(key, ctx):
            window(f"mbr3-home-mac-{key}-{ctx // 1024}k-full", C / "local_tasks_current26_r5.json", ctx, key, 6,
                   f", full 26 at its largest passing fit-gate context ({ctx})")
    sh(f"{M}/serve.sh stop", 120)
    rc, out = sh("/opt/homebrew/bin/colima start -p mbench", 900)
    sh("/opt/homebrew/bin/docker context use colima", 60)  # colima start switches the context; restore the default
    log(f"bench VM restarted for the grading batch rc={rc}")
    log("chain done; Mac server stopped; grading batch pending")


if __name__ == "__main__":
    main()
