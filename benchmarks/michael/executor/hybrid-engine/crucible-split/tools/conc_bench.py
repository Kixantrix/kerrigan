"""Concurrency microbench: N simultaneous streamed chat requests, each a distinct ~2K-token prompt and a fixed 512-token
decode (ignore_eos). Reports per-stream TTFT/decode and aggregate decode tok/s (sum of completion tokens / wall of the
decode window). usage: conc_bench.py URL MODEL N [EFFORT|none] [MAX_TOKENS] [PROMPT_WORDS]"""
import json, random, sys, threading, time, urllib.request

url, model, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
effort = sys.argv[4] if len(sys.argv) > 4 else "none"
max_tokens = int(sys.argv[5]) if len(sys.argv) > 5 else 512
words = int(sys.argv[6]) if len(sys.argv) > 6 else 1500
import os
spec = os.environ.get("SPEC")  # Crucible per-request MTP draft depth ("spec"); unset = server default (MTP-3)
W = "alpha beta gamma delta river stone cloud forest engine signal matrix vector kernel buffer packet lantern harbor copper violet".split()


def one(i, res):
    r = random.Random(1000 + i)
    prompt = (" ".join(r.choice(W) for _ in range(words)) +
              "\n\nWrite a detailed Python module implementing an LRU cache with tests. Variant %d." % i)
    body = {"model": model, "messages": [{"role": "user", "content": prompt}], "max_tokens": max_tokens, "stream": True,
            "ignore_eos": True, "temperature": 0.0, "stream_options": {"include_usage": True},
            **({"reasoning_effort": effort} if effort != "none" else {}), **({"spec": int(spec)} if spec is not None else {})}
    t0 = time.time(); first = None; usage = None
    try:
        req = urllib.request.Request(url + "/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=1800) as resp:
            for line in resp:
                s = line.decode().strip()
                if s.startswith("data:") and s != "data: [DONE]":
                    d = json.loads(s[5:])
                    if d.get("choices") and first is None: first = time.time()
                    if d.get("usage"): usage = d["usage"]
        t1 = time.time()
        res[i] = {"t0": t0, "first": first, "t1": t1, "prompt": usage["prompt_tokens"], "out": usage["completion_tokens"],
                  "ttft": round(first - t0, 2), "decode_tps": round((usage["completion_tokens"] - 1) / (t1 - first), 1)}
    except Exception as e:
        res[i] = {"error": repr(e)[:200]}


res = {}
threads = [threading.Thread(target=one, args=(i, res)) for i in range(n)]
for t in threads: t.start()
for t in threads: t.join()
ok = [v for v in res.values() if "error" not in v]
agg = None
if ok:
    start = min(v["first"] for v in ok); end = max(v["t1"] for v in ok)
    agg = round(sum(v["out"] for v in ok) / (end - start), 1)
print(json.dumps({"n": n, "spec": spec, "ok": len(ok), "aggregate_decode_tps": agg,
                  "per_stream_decode_tps": [v.get("decode_tps") for v in ok], "ttft_s": [v.get("ttft") for v in ok],
                  "prompt_tokens": [v.get("prompt") for v in ok], "errors": [v["error"] for v in res.values() if "error" in v]}))
