"""Mac fit-gate sampler (read-only): every PERIOD s record the llama-server process phys_footprint (+ peak), system
wired memory, memory_pressure free %, kernel pressure flag and swap use, until STOP exists or MAX seconds pass.
usage: mac_fit_sampler.py OUT.jsonl STOPFILE [MAX_SECONDS] [PERIOD]"""
import json, os, re, subprocess, sys, time
from pathlib import Path

out, stop = Path(sys.argv[1]), Path(sys.argv[2])
max_s = float(sys.argv[3]) if len(sys.argv) > 3 else 14400
period = float(sys.argv[4]) if len(sys.argv) > 4 else 2
run = lambda *a: subprocess.run(a, capture_output=True, text=True, timeout=20).stdout
KB = {"KB": 1024, "MB": 1024 ** 2, "GB": 1024 ** 3, "B": 1}


def size(text, label):
    m = re.search(rf"{label}:\s*([\d.]+)\s*(KB|MB|GB|B)\b", text)
    return int(float(m.group(1)) * KB[m.group(2)]) if m else None


t_end = time.time() + max_s
with out.open("a") as f:
    while not stop.exists() and time.time() < t_end:
        t = time.time()
        rec = {"t": t}
        try:
            pids = [p for p in run("/usr/bin/pgrep", "-f", os.environ.get("MB_FIT_PGREP", "llama-server.*--port 8090")).split() if p.isdigit()]
            rec["pid"] = int(pids[0]) if pids else None
            if rec["pid"]:
                fp = run("/usr/bin/footprint", "-p", str(rec["pid"]))
                rec["physFootprint"] = size(fp, "phys_footprint")
                rec["physFootprintPeak"] = size(fp, "phys_footprint_peak")
                m = re.search(r"^\s*([\d.]+)\s*(KB|MB|GB|B)\s+([\d.]+)\s*(KB|MB|GB|B)\s+\S+\s*\S*\s+\d+\s+mapped file", fp, re.M)
                rec["mappedFileCleanBytes"] = int(float(m.group(3)) * KB[m.group(4)]) if m else None
                rss = run("/bin/ps", "-o", "rss=", "-p", str(rec["pid"])).strip()
                rec["rssBytes"] = int(rss) * 1024 if rss.isdigit() else None
            vm = run("/usr/bin/vm_stat")
            page = int(re.search(r"page size of (\d+)", vm).group(1))
            wired = re.search(r"Pages wired down:\s+(\d+)", vm)
            rec["systemWiredBytes"] = int(wired.group(1)) * page if wired else None
            mp = re.search(r"free percentage:\s*(\d+)%", run("/usr/bin/memory_pressure", "-Q"))
            rec["freePercent"] = int(mp.group(1)) if mp else None
            flag = run("/usr/sbin/sysctl", "-n", "kern.memorystatus_vm_pressure_level").strip()
            rec["pressure"] = {"1": "normal", "2": "warning", "4": "critical"}.get(flag, flag or None)
            sw = re.search(r"used\s*=\s*([\d.]+)([MG])", run("/usr/sbin/sysctl", "-n", "vm.swapusage"))
            rec["swapUsedBytes"] = int(float(sw.group(1)) * (1024 ** 3 if sw.group(2) == "G" else 1024 ** 2)) if sw else None
        except Exception as error:  # preserved; unknown is never zero
            rec["err"] = f"{type(error).__name__}: {error}"[:200]
        f.write(json.dumps(rec) + "\n")
        f.flush()
        time.sleep(max(0, period - (time.time() - t)))
