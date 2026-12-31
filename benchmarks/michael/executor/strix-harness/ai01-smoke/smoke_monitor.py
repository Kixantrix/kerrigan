"""ai-01 live-use monitor during the ai-01 harness smoke (30 s): Clanker-visible first-token time (halogen-qwen4, 1 token),
eviction counter, Halogen in_flight, clanker-voice calls, load1. Appends JSON lines to ~/nc/smoke-monitor.jsonl."""
import json, os, re, subprocess, time, urllib.request
def get(url):
    with urllib.request.urlopen(url, timeout=5) as r: return r.read().decode()
out = os.path.expanduser("~/nc/smoke-monitor.jsonl")
while True:
    row = {"t": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    try: row["ttft_s"] = json.loads(subprocess.run(["python3", os.path.expanduser("~/nc/ttft_probe.py"), "1"], capture_output=True, text=True, timeout=130).stdout.strip().splitlines()[-1])["ttft_s"]
    except Exception as e: row["ttft_error"] = repr(e)[:120]
    try: row["evicted_s"] = float(re.search(r"^halogen:gpu_queues_evicted_seconds_total\S*\s+(\S+)", get("http://100.78.2.50:8731/metrics"), re.M).group(1))
    except Exception as e: row["evicted_error"] = repr(e)[:120]
    try: row["in_flight"] = json.loads(get("http://100.78.2.50:8731/health")).get("in_flight")
    except Exception as e: row["health_error"] = repr(e)[:120]
    try: row["voice_calls"] = json.loads(get("http://100.78.2.50:8766/healthz")).get("calls")
    except Exception as e: row["voice_error"] = repr(e)[:120]
    row["load1"] = float(open("/proc/loadavg").read().split()[0])
    with open(out, "a") as f: f.write(json.dumps(row) + "\n")
    time.sleep(30)
