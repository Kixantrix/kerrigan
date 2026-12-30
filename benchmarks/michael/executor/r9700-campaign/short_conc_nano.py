import json, sys, threading, time, urllib.request
E = "http://100.102.141.104:8790/v1/chat/completions"
P = ["Write a Python module implementing an LRU cache class with get/put, type hints and docstrings, plus 5 pytest tests.",
     "Write a 600-word story about a lighthouse keeper.", "Explain how a B-tree insert works, with a worked example.",
     "Write a bash script that rotates log files older than 7 days and compresses them."]
def stream(p, n=512):
    body = {"model": "nemochonk-nano-95b-a7b-preview", "messages": [{"role": "user", "content": p}], "max_tokens": n, "stream": True, "ignore_eos": True,
            "stream_options": {"include_usage": True}, "reasoning_effort": "low", "temperature": 0.0}
    t0 = time.time(); first = None; u = None
    with urllib.request.urlopen(urllib.request.Request(E, json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=900) as r:
        for line in r:
            s = line.decode().strip()
            if s.startswith("data:") and s != "data: [DONE]":
                d = json.loads(s[5:])
                if d.get("choices") and first is None: first = time.time()
                if d.get("usage"): u = d["usage"]
    t1 = time.time(); return (u["completion_tokens"] - 1) / (t1 - first), first - t0, t0, t1
for n in map(int, sys.argv[1:]):
    res = [None] * n
    def one(i): res[i] = stream(f"(request {i}) " + P[i % 4])
    ts = [threading.Thread(target=one, args=(i,)) for i in range(n)]; [t.start() for t in ts]; [t.join() for t in ts]
    toks = 511 * n; span = max(r[3] for r in res) - min(r[2] for r in res)
    print(json.dumps({"n": n, "aggregate_tps": round(toks / span, 1), "sum_per_stream": round(sum(r[0] for r in res), 1),
                      "per_stream_median": round(sorted(r[0] for r in res)[n // 2], 1), "ttft_max": round(max(r[1] for r in res), 2)}), flush=True)
