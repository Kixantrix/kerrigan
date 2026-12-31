"""Sample gpu_busy_percent of the R9700 (card1) and iGPU (card2) at 20 Hz while CMD runs. usage: busy_sample.py OUT.json -- CMD..."""
import json, subprocess, sys, threading, time
out = sys.argv[1]; cmd = sys.argv[sys.argv.index("--") + 1:]
cards = {"r9700": "/sys/class/drm/card1/device/gpu_busy_percent", "igpu": "/sys/class/drm/card2/device/gpu_busy_percent"}
samples = {k: [] for k in cards}; stop = False
def run():
    while not stop:
        for k, p in cards.items():
            try: samples[k].append(int(open(p).read()))
            except Exception: pass
        time.sleep(0.05)
t = threading.Thread(target=run); t.start()
r = subprocess.run(cmd, capture_output=True, text=True); stop = True; t.join()
res = {"cmd": " ".join(cmd), "stdout": r.stdout.strip()[-600:]}
for k, v in samples.items():
    v2 = v[len(v)//10: len(v) - len(v)//20] if len(v) > 40 else v
    res[k] = {"mean_busy_pct": round(sum(v2) / max(len(v2), 1), 1), "n": len(v2)}
json.dump(res, open(out, "w")); print(json.dumps({k: res[k] for k in cards}), r.stdout.strip()[-200:])
