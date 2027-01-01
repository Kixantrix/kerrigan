"""Michael Bench v31 harness placement (operator side). Runs a BYOK cohort from the Strix harness on ai-01, ai-02, either
(auto), or split across both behind one queue server.

usage: mb_dispatch.py ALIAS MODEL PROXY_PORT ORDER_JSON N --model-host ai-01|ai-02 [--harness-host ai-01|ai-02|auto]
                      [--split] [--servers "c1 c2"] [-- extra byok_cohort args]
- auto: the box not hosting the model; if that box fails its gate (MemAvailable < 12 GiB or load1 > 16; ai-01's Clanker live-use gate is lifted since
  Clanker was stopped 2026-12-31, opt back in with MB_AI01_LIVE_GATE=1), the other box if it passes; else refuse.
- --split: N workers divided across both hosts (ceil on the model-less host), all claiming from queue_server.py on ai-02.
- Safety proof: MB_DISPATCH_SAFETY (default mbr7-v31r53-safety, sealed at native-v31-r53 08211299 (grader r5.3); present on both hosts).
- Every run writes <files>/dispatch/<ALIAS>.json (placement, gates, split, claims) and pulls each host's root to the Mac."""
import json, math, os, subprocess, sys, time
SSH = ["ssh", "-i", os.path.expanduser("~/.ssh/homelab_ed25519"), "-o", "BatchMode=yes", "-o", "ConnectTimeout=20"]
TAIL = {"ai-01": "100.78.2.50", "ai-02": "100.102.141.104"}
QUEUE_URL = "http://100.102.141.104:8805/claim"
F = "/Users/mvh/.copilot/session-state/aedc6f27-7928-4104-92d4-6bd71919d020/files"
OWNED = "/Users/mvh/.copilot/session-state/a45ee9a4-394e-4af7-afba-d8f78ae19672/files/local-mxc"

def sh(host, cmd, inp=None, timeout=600):
    return subprocess.run(SSH + [f"ops@{host}", cmd], input=inp, capture_output=True, text=True, timeout=timeout)

def gate(host):
    g = {"host": host}
    out = sh(host, "awk '/MemAvailable/{print $2}' /proc/meminfo; cut -d' ' -f1 /proc/loadavg").stdout.split()
    g["memAvailableGiB"], g["load1"] = round(int(out[0]) / 2**20, 1), float(out[1])
    ok = g["memAvailableGiB"] >= 12 and g["load1"] <= 16
    if host == "ai-01" and os.environ.get("MB_AI01_LIVE_GATE") == "1":
        # Clanker live-use gate (lifted 2026-12-31: Clanker stopped by user direction). Opt back in with MB_AI01_LIVE_GATE=1.
        q = sh(host, "curl -s -m5 http://100.78.2.50:8766/healthz; echo; curl -s -m5 http://100.78.2.50:8731/health; echo; "
                     "curl -s -m5 http://100.78.2.50:8731/metrics | grep '^halogen:gpu_queues_evicted_seconds_total'; sleep 20; "
                     "curl -s -m5 http://100.78.2.50:8731/metrics | grep '^halogen:gpu_queues_evicted_seconds_total'").stdout.splitlines()
        try:
            g["voiceCalls"] = json.loads(q[0])["calls"]; g["halogenInFlight"] = json.loads(q[1]).get("in_flight")
            ev = [float(l.split()[-1]) for l in q[2:4]]; g["evictionGrowth"] = ev[1] - ev[0]
        except Exception as e:
            g["error"] = repr(e)[:200]; ok = False
        else:
            ok = ok and g["voiceCalls"] == 0 and g["halogenInFlight"] == 0 and g["evictionGrowth"] == 0
    elif host == "ai-01":
        g["liveGate"] = "lifted (Clanker stopped 2026-12-31)"
    g["ok"] = ok
    return g

def main():
    a = sys.argv[1:]; extra = a[a.index("--") + 1:] if "--" in a else []; a = a[:a.index("--")] if "--" in a else a
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    alias, model, port, order_file, n = a[0], a[1], a[2], a[3], int(a[4])
    mhost = opt("--model-host"); hh = opt("--harness-host", "auto"); split = "--split" in a; servers = opt("--servers", "")
    other = {"ai-01": "ai-02", "ai-02": "ai-01"}
    gates = {h: gate(h) for h in ("ai-01", "ai-02")}
    if split:
        hosts = [h for h in ("ai-01", "ai-02") if gates[h]["ok"]]
        if len(hosts) < 2: sys.exit(f"split refused: gates {gates}")
        first = other[mhost]; plan = {first: math.ceil(n / 2), mhost: n // 2}
    else:
        if hh == "auto":
            pick = other[mhost] if gates[other[mhost]]["ok"] else (mhost if gates[mhost]["ok"] else None)
            if not pick: sys.exit(f"no harness host passes its gate: {gates}")
            hh = pick
        elif not gates[hh]["ok"]:
            sys.exit(f"harness host {hh} fails its gate: {gates[hh]}")
        plan = {hh: n}
    order = open(order_file).read()
    sh("ai-02", f"mkdir -p ~/nc/queues && cat > ~/nc/queues/{alias}.json && rm -f ~/nc/queues/{alias}.claims.jsonl; "
                "systemctl --user is-active -q mb-queue || { systemctl --user reset-failed mb-queue 2>/dev/null; "
                "systemd-run --user --unit mb-queue python3 /home/ops/nc/queue_server.py 100.102.141.104:8805; sleep 1; }", inp=order)
    record = {"alias": alias, "model": model, "modelHost": mhost, "proxy": f"{TAIL[mhost]}:{port}", "workers": plan,
              "mode": "cross-host-queue" if split else "queue-server", "queue": QUEUE_URL, "gates": gates,
              "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "extra": extra}
    os.makedirs(f"{F}/dispatch", exist_ok=True); json.dump(record, open(f"{F}/dispatch/{alias}.json", "w"), indent=1)
    procs = []
    for host, k in plan.items():
        if not k: continue
        env = (f"MB_BYOK_SAFETY={os.environ.get('MB_DISPATCH_SAFETY', 'mbr7-v31r53-safety')} MB_QUEUE_URL={QUEUE_URL} MB_MODEL_HOST={TAIL[mhost]} MB_HARNESS_HOST={host}")
        cmd = (f"MB_ENV='{env}' ~/nc/mb_run.sh {alias}-{host} '{servers}' -- /srv/mbench/controllers/lanes.sh "
               f"{alias} {model} {port} unused {k} {' '.join(extra)}")
        procs.append((host, subprocess.Popen(SSH + [f"ops@{host}", cmd], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)))
    for host, p in procs:
        out = p.communicate()[0]; record.setdefault("hostResults", {})[host] = out.strip().splitlines()[-2:]
    record["claims"] = [json.loads(l) for l in sh("ai-02", f"cat ~/nc/queues/{alias}.claims.jsonl").stdout.splitlines() if l.strip()]
    record["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    for host in plan:
        tar = subprocess.run(SSH + [f"ops@{host}", f"sudo -n tar cf - -C /srv/mbench/owned {alias}"], capture_output=True)
        subprocess.run(["tar", "xf", "-", "-C", OWNED], input=tar.stdout)
    json.dump(record, open(f"{F}/dispatch/{alias}.json", "w"), indent=1)
    json.dump(record, open(f"{OWNED}/{alias}/dispatch.json", "w"), indent=1)
    print(json.dumps({k: record[k] for k in ("alias", "mode", "workers", "hostResults")}, indent=1))

main()
