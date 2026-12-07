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
}
ORDER = ["iq3xxs", "q3ks", "iq3m", "q3kxl", "iq2m"]  # fit-gate in download order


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


def fit(key, ctx):
    alias = f"mbr3-home-mac-{key}-{ctx // 1024}k-fit"
    if not serve(key, ctx):
        return None
    window(alias, C / "local_tasks_fit1.json", ctx, key, 2, ", fit gate on kirkland-compose")
    rc, out = sh(f"python3 {C}/mac_fit_report.py {alias}", 120)
    try:
        mem = json.loads(out)["memory"]
    except Exception:
        log(f"fit report failed {alias}: {out[-300:]}")
        return None
    log(f"fit {alias} footprint={mem['footprintGB']} pass={mem['fitPass']} swap={mem['swapFirstGB']}->{mem['swapMaxGB']} minFree={mem['minFreePercent']} {mem['pressures']}")
    return mem


def main():
    log("chain start")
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
    results = {}
    for key in ORDER:
        if not wait_until(lambda: sha_state(key) != "wait", 4 * 3600, 30):
            log(f"skip {key}: download not verified in time"); continue
        if sha_state(key) != "ok":
            log(f"skip {key}: {sha_state(key)}"); continue
        results[key] = {ctx: fit(key, ctx) for ctx in (131072, 262144)}
    (F / "chain-fit.json").write_text(json.dumps(results, indent=1))
    size = lambda k: (M / BUILDS[k][0] / BUILDS[k][1]).stat().st_size
    passing = [(k, max(c for c, m in r.items() if m and m["fitPass"])) for k, r in results.items()
               if any(m and m["fitPass"] for m in r.values())]
    passing.sort(key=lambda kc: -size(kc[0]))
    log(f"bench order {passing}")
    for key, ctx in passing:
        if serve(key, ctx):
            window(f"mbr3-home-mac-{key}-{ctx // 1024}k-full", C / "local_tasks_current26_r5.json", ctx, key, 6,
                   f", full 26 at its largest passing fit-gate context ({ctx})")
    # Q2_K_XL: remaining 18 tasks at 131K (its subset already ran)
    done8 = {o["task"] for o in json.loads((S / "mbr3-home-mac-q2kxl-131k-s8" / "finalized.json").read_text())["outcomes"]
             if o["status"] in ("pass", "fail")}
    rest = [t for t in json.loads((C / "local_tasks_current26_r5.json").read_text()) if t not in done8]
    (C / "local_tasks_rest18.json").write_text(json.dumps(rest))
    if serve("q2xl", 131072):
        window("mbr3-home-mac-q2kxl-131k-r18", C / "local_tasks_rest18.json", 131072, "q2xl", 6,
               ", remaining tasks of the 26 (its subset ran as mbr3-home-mac-q2kxl-131k-s8: 6 scored; kirkland stopped by the swap guard during an operator download, vhs unrun; both rerun here)")
    sh(f"{M}/serve.sh stop", 120)
    rc, out = sh("/opt/homebrew/bin/colima start -p mbench", 900)
    sh("/opt/homebrew/bin/docker context use colima", 60)  # colima start switches the context; restore the default
    log(f"bench VM restarted for the grading batch rc={rc}")
    log("chain done; Mac server stopped; grading batch pending")


if __name__ == "__main__":
    main()
