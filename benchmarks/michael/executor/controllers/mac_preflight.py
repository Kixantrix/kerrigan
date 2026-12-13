"""Mac window preflight (user direction 2026-12-07): refuse to start if any OTHER local model server is resident or the
bench VM (Colima 'mbench') is running, and record the system memory baseline (wired, compressor, swap, free %).
Only the target server (the process listening on the condition's loopback port) is allowed."""
import re, subprocess

SERVER_PATTERNS = (  # (label, regex over the full command line)
    ("mtplx", r"\bmtplx\b"), ("mlx-server", r"\bmlx_lm\.server\b|\bmlx-server\b"), ("llama-server", r"\bllama-server\b"),
    ("ollama", r"\bollama\b"), ("lm-studio", r"LM Studio|\blms\b|lmstudio"), ("vllm", r"\bvllm\b"),
    ("halogen", r"\bhalogen\b|flash[-_]serve"), ("lucebox", r"\blucebox\b"), ("koboldcpp", r"\bkoboldcpp\b"),
)
BENCH_VM = re.compile(r"_lima/colima-mbench/")


def run(*a):
    return subprocess.run(a, capture_output=True, text=True, timeout=20).stdout


def listener_pid(port, lsof=None):
    out = lsof if lsof is not None else run("/usr/sbin/lsof", "-nP", f"-iTCP:{port}", "-sTCP:LISTEN", "-t")
    pids = [int(p) for p in out.split() if p.isdigit()]
    return pids[0] if pids else None


def violations(ps_text, target_pid, exclude=()):
    """ps_text: 'PID ARGS' lines. Returns refusal reasons (empty = clean). exclude: the preflight's own process chain,
    whose arguments may name the target (e.g. a model id containing 'mtplx'); they are not servers."""
    found = []
    for line in ps_text.splitlines():
        m = re.match(r"\s*(\d+)\s+(.*)", line)
        if not m:
            continue
        pid, args = int(m.group(1)), m.group(2)
        if pid in exclude:
            continue
        exe = args.split()[0].rsplit("/", 1)[-1] if args.split() else ""
        # shells/wrappers only mention servers in their arguments (e.g. a disclosure string); they are not servers
        if "mac_preflight" in args or exe in ("grep", "pgrep", "ps", "bash", "sh", "zsh", "dash", "caffeinate", "timeout"):
            continue
        if BENCH_VM.search(args) and "hostagent" in args:
            found.append(f"bench VM running (colima mbench, pid {pid})")
            continue
        for label, rx in SERVER_PATTERNS:
            if re.search(rx, args) and pid != target_pid:
                found.append(f"other model server resident: {label} (pid {pid})")
                break
    return found


def baseline():
    vm = run("/usr/bin/vm_stat")
    page = int(re.search(r"page size of (\d+)", vm).group(1))
    pages = lambda label: int(re.search(rf"{label}:\s+(\d+)", vm).group(1)) * page
    sw = re.search(r"used\s*=\s*([\d.]+)([MG])", run("/usr/sbin/sysctl", "-n", "vm.swapusage"))
    free = re.search(r"free percentage:\s*(\d+)%", run("/usr/bin/memory_pressure", "-Q"))
    flag = run("/usr/sbin/sysctl", "-n", "kern.memorystatus_vm_pressure_level").strip()
    return {"wiredBytes": pages("Pages wired down"), "compressorBytes": pages("Pages occupied by compressor"),
            "swapUsedBytes": int(float(sw.group(1)) * (1024 ** 3 if sw.group(2) == "G" else 1024 ** 2)) if sw else None,
            "freePercent": int(free.group(1)) if free else None,
            "pressure": {"1": "normal", "2": "warning", "4": "critical"}.get(flag, flag)}


def own_chain():
    """This process and its ancestors (the controller/wrapper chain that runs the preflight)."""
    import os
    parents = {}
    for line in run("/bin/ps", "-axo", "pid=,ppid=").splitlines():
        a = line.split()
        if len(a) == 2 and a[0].isdigit() and a[1].isdigit():
            parents[int(a[0])] = int(a[1])
    chain, pid = set(), os.getpid()
    while pid > 1 and pid not in chain:
        chain.add(pid)
        pid = parents.get(pid, 0)
    return chain


def preflight(port):
    target = listener_pid(port)
    reasons = violations(run("/bin/ps", "-axww", "-o", "pid=,args="), target, own_chain())
    if target is None:
        reasons.append(f"no target server listening on 127.0.0.1:{port}")
    return {"targetPid": target, "refusals": reasons, "baseline": baseline()}


if __name__ == "__main__":
    import json, sys
    r = preflight(int(sys.argv[1]))
    print(json.dumps(r, indent=1))
    sys.exit(1 if r["refusals"] else 0)
