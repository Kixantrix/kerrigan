"""Lane A interference + R9700 power sweep (box-side). Streams fixed prompts with ignore_eos; samples R9700 hwmon power/temps
at 4 Hz during each request. usage: lane_bench.py interference | power CAP_W [CAP_W...]"""
import json, sys, threading, time, urllib.request, glob, random, statistics
GL = ("http://127.0.0.1:8751/v1/chat/completions", "glimmer", {"chat_template_kwargs": {"reasoning_effort": "low"}, "temperature": 1.0, "top_p": 0.95, "top_k": 64})
FN = ("http://100.102.141.104:8790/v1/chat/completions", "nemochonk-nano-95b-a7b-preview", {"reasoning_effort": "low", "temperature": 1.0})
HW = glob.glob("/sys/class/drm/card1/device/hwmon/hwmon*")[0]
CODE = "Write a Python module implementing an LRU cache class with get/put, type hints and docstrings, plus 5 pytest tests."
PROSE = "Write a 600-word story about a lighthouse keeper."
random.seed(7); W = "alpha beta gamma delta river stone cloud forest engine signal matrix vector kernel buffer packet".split()
P8K = "Run %s. " + " ".join(random.choice(W) for _ in range(6000)) + "\nSummarise the text above in one sentence."
rd = lambda f: int(open(f"{HW}/{f}").read())

def stream(target, prompt, n):
    url, model, extra = target
    body = {"model": model, "messages": [{"role": "user", "content": prompt}], "max_tokens": n, "stream": True,
            "stream_options": {"include_usage": True}, "ignore_eos": True, **extra}
    t0 = time.time(); first = None; usage = None
    with urllib.request.urlopen(urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=1800) as r:
        for line in r:
            s = line.decode().strip()
            if s.startswith("data:") and s != "data: [DONE]":
                d = json.loads(s[5:])
                if d.get("choices") and first is None: first = time.time()
                if d.get("usage"): usage = d["usage"]
    t1 = time.time()
    return {"prompt": usage["prompt_tokens"], "out": usage["completion_tokens"], "ttft": round(first - t0, 2),
            "prefill_tps": round(usage["prompt_tokens"] / (first - t0), 1), "decode_tps": round((usage["completion_tokens"] - 1) / (t1 - first), 1),
            "t0": t0, "first": first, "t1": t1}

class Sampler(threading.Thread):
    def __init__(self): super().__init__(daemon=True); self.rows = []; self.stop = False
    def run(self):
        while not self.stop:
            self.rows.append((time.time(), rd("power1_average") / 1e6, rd("temp1_input") / 1e3, rd("temp2_input") / 1e3, rd("temp3_input") / 1e3,
                              int(open(f"{HW}/fan1_input").read()) if glob.glob(f"{HW}/fan1_input") else None))
            time.sleep(0.25)
    def window(self, a, b):
        w = [r for r in self.rows if a <= r[0] <= b]
        return {"avg_w": round(statistics.mean(r[1] for r in w), 1), "peak_w": round(max(r[1] for r in w), 1),
                "max_edge_c": max(r[2] for r in w), "max_junction_c": max(r[3] for r in w), "max_mem_c": max(r[4] for r in w),
                "max_fan_rpm": max((r[5] or 0) for r in w)} if w else {}

def measured(target, prompt, n, s):
    r = stream(target, prompt, n)
    dec = s.window(r["first"], r["t1"]); pre = s.window(r["t0"], r["first"])
    r["decode_power"] = dec; r["prefill_power"] = pre
    if dec: r["j_per_out_token"] = round(dec["avg_w"] * (r["t1"] - r["first"]) / max(1, r["out"] - 1), 3)
    for k in ("t0", "first", "t1"): r.pop(k)
    return r

mode = sys.argv[1]; s = Sampler(); s.start(); out = {}
if mode == "interference":
    out["gl_alone"] = stream(GL, CODE, 768); out["fn_alone"] = stream(FN, CODE, 768)
    res = {}
    th = threading.Thread(target=lambda: res.__setitem__("fn", stream(FN, CODE, 1536))); th.start(); time.sleep(2)
    res["gl"] = stream(GL, CODE, 768); th.join()
    out["gl_with_fn_decoding"] = res["gl"]; out["fn_with_gl_decoding"] = res["fn"]
    res = {}
    th = threading.Thread(target=lambda: res.__setitem__("gl", stream(GL, CODE, 1536))); th.start(); time.sleep(1)
    res["fn"] = stream(FN, CODE, 768); th.join()
    out["fn_with_gl_decoding_b"] = res["fn"]
    for v in out.values(): [v.pop(k, None) for k in ("t0", "first", "t1")]
else:
    for cap in sys.argv[2:]:
        open(f"{HW}/power1_cap", "w").write(str(int(cap) * 1_000_000)) if False else None
        import subprocess; subprocess.run(["sudo", "-n", "tee", f"{HW}/power1_cap"], input=str(int(cap) * 1_000_000).encode(), stdout=subprocess.DEVNULL, check=True)
        time.sleep(3); a = time.time(); time.sleep(15); idle = s.window(a, time.time())
        G0 = (GL[0], GL[1], {**GL[2], "temperature": 0.0})
        row = {"cap_w": int(cap), "cap_read": rd("power1_cap") / 1e6, "idle": idle,
               "pp8k": [measured(G0, P8K % f"{cap}-{i}-{time.time()}", 64, s) for i in range(2)],
               "code": [measured(G0, CODE, 768, s) for i in range(3)], "prose": [measured(G0, PROSE, 768, s) for i in range(3)]}
        out[cap] = row; print(json.dumps(row), flush=True)
s.stop = True; print(json.dumps(out))
