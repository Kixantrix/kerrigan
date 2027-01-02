"""R9700 power-cap sweep on the running split server (config E+vision). For each cap: set power1_cap (sudo tee), read it
back, then measure N=1/4/8 decode (nsweep.py), 640-token and 12K prefill (prefill_probe.py), sampling R9700 and iGPU
hwmon power1_average at 2 Hz during each measurement. Always restores the starting cap.
usage: pwsweep.py OUT.jsonl CAP_W [CAP_W ...]"""
import json, subprocess, sys, threading, time

R9700 = "/sys/class/drm/card1/device/hwmon/hwmon8"
IGPU = next(iter(subprocess.run("ls -d /sys/class/drm/card2/device/hwmon/hwmon*", shell=True, capture_output=True,
                                 text=True).stdout.split()))
U, M = "http://localhost:8790/v1", "nemochonk-nano-95b-a7b-preview"
rd = lambda p: int(open(p).read())
samples = []
stop = False


def sampler():
    while not stop:
        try:
            samples.append((time.time(), rd(f"{R9700}/power1_average") / 1e6, rd(f"{IGPU}/power1_average") / 1e6))
        except OSError:
            pass
        time.sleep(0.5)


def window(a, b):
    s = [x for x in samples if a <= x[0] <= b]
    if not s:
        return None
    return {"r9700_w": round(sum(x[1] for x in s) / len(s), 1), "igpu_w": round(sum(x[2] for x in s) / len(s), 1),
            "r9700_peak_w": round(max(x[1] for x in s), 1), "n": len(s)}


def measure(label, cmd):
    a = time.time()
    out = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd="/home/ops/nc", timeout=2400).stdout
    b = time.time()
    return {"test": label, "seconds": round(b - a, 1), "power": window(a, b), "out": out.strip().splitlines()[-3:]}


def set_cap(w):
    subprocess.run(["sudo", "-n", "tee", f"{R9700}/power1_cap"], input=str(int(w) * 1_000_000).encode(),
                   stdout=subprocess.DEVNULL, check=True)
    time.sleep(3)
    return rd(f"{R9700}/power1_cap") / 1e6


start_cap = rd(f"{R9700}/power1_cap") / 1e6
threading.Thread(target=sampler, daemon=True).start()
out = open(sys.argv[1], "a")
try:
    for cap in sys.argv[2:]:
        row = {"cap_w": int(cap), "t": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        try:
            row["cap_read"] = set_cap(cap)
        except subprocess.CalledProcessError as e:
            row["cap_error"] = str(e); out.write(json.dumps(row) + "\n"); out.flush(); print(json.dumps(row)); continue
        a = time.time(); time.sleep(10); row["idle"] = window(a, time.time())
        row["decode"] = [measure(f"decode N={n}", f"python3 nsweep.py {U} pw-{cap} {n}:-") for n in (1, 4, 8)]
        row["prefill640"] = [measure("prefill 640", f"python3 prefill_probe.py {U} 300") for _ in range(2)]
        row["prefill12k"] = measure("prefill 12K", f"python3 prefill_probe.py {U} 6000")
        out.write(json.dumps(row) + "\n"); out.flush(); print(json.dumps(row), flush=True)
finally:
    stop = True
    print(json.dumps({"restored_cap": set_cap(start_cap), "start_cap": start_cap}), flush=True)
