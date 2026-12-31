#!/usr/bin/env python3
"""Michael Bench model-load guard (2026-12-31, after ai-02 hung on a Vulkan load of a 128.7 GiB model across iGPU + R9700).

Three layers, because amdgpu GTT pages are generally not charged to a cgroup's memory controller (a MemoryMax alone would not
have stopped the hang):
  check : refuse a launch plan before it starts.
          - any backend: iGPU plan (weights + KV + buffers on the iGPU) + 12 GiB host reserve must fit MemTotal;
          - vulkan     : iGPU plan must be <= 100 GiB (RADV reports ~127.5 GiB and the host has 125 GiB);
          - hip        : iGPU plan must be <= 116 GiB (ttm/gttsize 124 GiB minus headroom; HIP ran 115 GiB safely).
  watch : 1 Hz MemAvailable watchdog for one container; below the floor (default 6 GiB) it kills that container
          (podman kill <name>, one named container only) and logs it, so an overcommit kills the process, not the box.
  run   : check, then start the watchdog and `podman run --memory <cap> --memory-swap <cap> ...` (host-side allocations capped
          by the container cgroup), wait for it, stop the watchdog.

usage:
  mb_guard.py check --backend vulkan|hip|crucible --igpu-gib X [--dgpu-gib Y]
  mb_guard.py watch NAME [--floor-gib 6]
  mb_guard.py watch-all [--floor-gib 6]   (standing service: kills only allowlisted bench containers, largest first)
  mb_guard.py run --backend B --igpu-gib X [--dgpu-gib Y] [--mem-cap-gib 16] -- podman-run-args...  (must include --name NAME)
"""
import argparse, json, os, subprocess, sys, time

LIMITS = {"vulkan": 100.0, "hip": 116.0, "crucible": 116.0}
HOST_RESERVE = 12.0
LOG = os.path.expanduser("~/nc/mb-guard.log")


def gib(field):
    for line in open("/proc/meminfo"):
        if line.startswith(field + ":"):
            return int(line.split()[1]) / 2**20
    raise KeyError(field)


def log(event):
    event = {"t": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **event}
    with open(LOG, "a") as f:
        f.write(json.dumps(event) + "\n")
    print(json.dumps(event), file=sys.stderr, flush=True)


def check(backend, igpu, dgpu=0.0):
    total = gib("MemTotal"); limit = LIMITS[backend]; problems = []
    if igpu > limit:
        problems.append(f"{backend} iGPU plan {igpu:.1f} GiB > {limit:.0f} GiB limit")
    if igpu + HOST_RESERVE > total:
        problems.append(f"iGPU plan {igpu:.1f} GiB + {HOST_RESERVE:.0f} GiB host reserve > MemTotal {total:.1f} GiB")
    if dgpu > 31.0:
        problems.append(f"R9700 plan {dgpu:.1f} GiB > 31 GiB")
    log({"guard": "check", "backend": backend, "igpuGiB": igpu, "dgpuGiB": dgpu, "ok": not problems, "problems": problems})
    return not problems


def watch(name, floor):
    log({"guard": "watch-start", "container": name, "floorGiB": floor})
    seen = False
    while True:
        running = subprocess.run(["podman", "inspect", "-f", "{{.State.Running}}", name],
                                 capture_output=True, text=True).stdout.strip() == "true"
        if running:
            seen = True
        elif seen:
            log({"guard": "watch-end", "container": name}); return 0
        avail = gib("MemAvailable")
        if running and avail < floor:
            subprocess.run(["podman", "kill", name], capture_output=True)
            log({"guard": "KILLED", "container": name, "memAvailableGiB": round(avail, 2), "floorGiB": floor}); return 3
        time.sleep(1)


BENCH_CONTAINERS = ("crucible-nano", "paiton-glimmer", "m5l", "m5v", "h8", "h8-rpc", "ta-srv", "ta-vk", "hy-llama", "crucible-fn", "crucible-split", "mb-crbuild-crsplit")


def watch_all(floor):
    """Standing watchdog: below the MemAvailable floor, kill running allowlisted bench containers (never standing services such as
    halogen, halogen-qwen4, searxng or clanker), one per second, until memory recovers."""
    log({"guard": "watch-all-start", "floorGiB": floor, "allowlist": BENCH_CONTAINERS})
    while True:
        avail = gib("MemAvailable")
        if avail < floor:
            out = subprocess.run(["podman", "ps", "--format", "{{.Names}}"], capture_output=True, text=True).stdout.split()
            victims = [n for n in out if n in BENCH_CONTAINERS]
            if victims:
                subprocess.run(["podman", "kill", victims[0]], capture_output=True)
                log({"guard": "KILLED", "container": victims[0], "memAvailableGiB": round(avail, 2), "floorGiB": floor})
        time.sleep(1)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "run":
        argv = sys.argv[2:]; split = argv.index("--") if "--" in argv else len(argv)
        p = argparse.ArgumentParser(); p.add_argument("--backend", required=True, choices=LIMITS)
        p.add_argument("--igpu-gib", type=float, required=True); p.add_argument("--dgpu-gib", type=float, default=0.0)
        p.add_argument("--mem-cap-gib", type=float, default=16.0); p.add_argument("--floor-gib", type=float, default=6.0)
        a = p.parse_args(argv[:split]); rest = argv[split + 1:]
        if "--name" not in rest:
            sys.exit("mb_guard run: podman args must include --name")
        name = rest[rest.index("--name") + 1]
        if not check(a.backend, a.igpu_gib, a.dgpu_gib):
            sys.exit(2)
        w = subprocess.Popen([sys.executable, __file__, "watch", name, "--floor-gib", str(a.floor_gib)])
        cap = f"{int(a.mem_cap_gib)}g"
        rc = subprocess.run(["podman", "run", "--memory", cap, "--memory-swap", cap, *rest]).returncode
        w.terminate(); sys.exit(rc)
    p = argparse.ArgumentParser(); sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check"); c.add_argument("--backend", required=True, choices=LIMITS)
    c.add_argument("--igpu-gib", type=float, required=True); c.add_argument("--dgpu-gib", type=float, default=0.0)
    w = sub.add_parser("watch"); w.add_argument("name"); w.add_argument("--floor-gib", type=float, default=6.0)
    wa = sub.add_parser("watch-all"); wa.add_argument("--floor-gib", type=float, default=6.0)
    a = p.parse_args()
    if a.cmd == "watch-all":
        watch_all(a.floor_gib)
    if a.cmd == "check":
        sys.exit(0 if check(a.backend, a.igpu_gib, a.dgpu_gib) else 2)
    sys.exit(watch(a.name, a.floor_gib))


if __name__ == "__main__":
    main()
