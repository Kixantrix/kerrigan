"""Michael Bench harness recorder (1 Hz): mb-harness.slice memory/CPU/PSI + per-child-cgroup peaks, loop-image disk, host
MemAvailable, GPU GTT/VRAM in use and inference-container memory. usage: mb_memrec.py OUT.jsonl [container ...]"""
import glob, json, os, subprocess, sys, time
SL = "/sys/fs/cgroup/mb.slice/mb-harness.slice"
out, names = sys.argv[1], sys.argv[2:]

def rd(p, default=None):
    try:
        with open(p) as f: return f.read().strip()
    except OSError: return default

def kv(p):
    d = {}
    for ln in (rd(p, "") or "").splitlines():
        k, _, v = ln.partition(" ")
        if v.isdigit(): d[k] = int(v)
    return d

def psi(p):
    r = {}
    for ln in (rd(p, "") or "").splitlines():
        kind, *fields = ln.split()
        r[kind] = {k: float(v) for k, v in (f.split("=") for f in fields)}
    return r

def gpus():
    g = {}
    for dev in glob.glob("/sys/class/drm/card*/device"):
        did = rd(dev + "/device")
        tag = {"0x1586": "igpu", "0x7551": "r9700"}.get(did)
        if tag and tag not in g:
            g[tag] = {k: int(rd(f"{dev}/mem_info_{k}_used", "0") or 0) for k in ("gtt", "vram")}
    return g

def container_cgroups():
    cg = {}
    for n in names:
        try:
            pid = subprocess.run(["podman", "inspect", "-f", "{{.State.Pid}}", n], capture_output=True, text=True, timeout=10).stdout.strip()
            path = rd(f"/proc/{pid}/cgroup", "").split("::", 1)[-1]
            if pid and pid != "0" and path: cg[n] = "/sys/fs/cgroup" + path
        except Exception: pass
    return cg

cgs, last_cg = container_cgroups(), time.time()
with open(out, "a") as f:
    while True:
        t = time.time()
        if t - last_cg > 60: cgs, last_cg = container_cgroups(), t
        ms = kv(SL + "/memory.stat")
        children = {}
        for d in glob.glob(SL + "/**/memory.peak", recursive=True):
            c = os.path.dirname(d)
            if c == SL: continue
            cur = int(rd(c + "/memory.current", "0") or 0)
            if cur > 32 << 20 and not glob.glob(c + "/*/memory.current"):  # leaf cgroups above 32 MiB
                children[c[len(SL) + 1:]] = {"cur": cur, "peak": int(rd(d, "0") or 0)}
        vfs, root = os.statvfs("/srv/mbench"), os.statvfs("/")
        mi = {k: int(v.split()[0]) * 1024 for k, v in (ln.split(":", 1) for ln in open("/proc/meminfo")) if k in ("MemAvailable", "MemFree")}
        rec = {"t": round(t, 2),
               "slice": {"cur": int(rd(SL + "/memory.current", "0")), "peak": int(rd(SL + "/memory.peak", "0")),
                         "anon": ms.get("anon"), "file": ms.get("file"), "kernel": ms.get("kernel"), "shmem": ms.get("shmem"),
                         "psi": psi(SL + "/memory.pressure"), "cpu_usec": kv(SL + "/cpu.stat").get("usage_usec"),
                         "pids": int(rd(SL + "/pids.current", "0"))},
               "children": children,
               "disk": {"loop_used": (vfs.f_blocks - vfs.f_bfree) * vfs.f_frsize, "root_free": root.f_bavail * root.f_frsize},
               "host": mi, "gpu": gpus(),
               "servers": {n: {"cur": int(rd(p + "/memory.current", "0") or 0), "anon": kv(p + "/memory.stat").get("anon")} for n, p in cgs.items()}}
        f.write(json.dumps(rec) + "\n"); f.flush()
        time.sleep(max(0, 1 - (time.time() - t)))
