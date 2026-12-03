"""Sample cache-dir usage and NVMe write counters on a home box over ssh (read-only), every N s until stop file exists."""
import json, subprocess, sys, time
from pathlib import Path

host, cache_dir, dev, out, stop = sys.argv[1], sys.argv[2], sys.argv[3], Path(sys.argv[4]), Path(sys.argv[5])
period = float(sys.argv[6]) if len(sys.argv) > 6 else 5
cmd = (f"du -sb {cache_dir} 2>/dev/null | cut -f1; cat /sys/block/{dev}/stat; "
       f"grep -E '^(MemAvailable|Dirty|Writeback):' /proc/meminfo")
with out.open("a") as f:
    while not stop.exists():
        t = time.time()
        try:
            r = subprocess.run(["ssh", "-i", str(Path.home() / ".ssh/homelab_ed25519"), "-o", "BatchMode=yes",
                                "-o", "ConnectTimeout=5", f"ops@{host}", cmd], capture_output=True, text=True, timeout=20)
            lines = r.stdout.strip().splitlines()
            du = int(lines[0]) if lines and lines[0].isdigit() else None
            stat = next((l.split() for l in lines if len(l.split()) >= 11 and l.split()[0].isdigit() and l.split()[6].isdigit()), None)
            mem = {l.split(":")[0]: int(l.split()[1]) * 1024 for l in lines if l.endswith("kB")}
            rec = {"t": t, "cacheBytes": du, "sectorsRead": int(stat[2]) if stat else None,
                   "sectorsWritten": int(stat[6]) if stat else None, **mem, "err": r.stderr.strip()[:200] or None}
        except Exception as e:  # preserved, never zero
            rec = {"t": t, "err": f"{type(e).__name__}: {e}"[:200]}
        f.write(json.dumps(rec) + "\n"); f.flush()
        time.sleep(max(0, period - (time.time() - t)))
