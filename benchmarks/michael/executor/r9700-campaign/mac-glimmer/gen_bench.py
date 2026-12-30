"""Generic streaming microbench: python3 gen_bench.py URL MODEL EFFORT TEMP [repeats]. Code/prose decode (768, ignore_eos), 8K and 32K cold prefill."""
import json, sys, time, urllib.request, random
url, model, effort, temp = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]); reps = int(sys.argv[5]) if len(sys.argv) > 5 else 1
W = "alpha beta gamma delta river stone cloud forest engine signal matrix vector kernel buffer packet lantern harbor copper violet".split()
def filler(seed, n): r = random.Random(seed); return " ".join(r.choice(W) for _ in range(n))
def stream(p, n):
    body = {"model": model, "messages": [{"role": "user", "content": p}], "max_tokens": n, "stream": True, "ignore_eos": True,
            "stream_options": {"include_usage": True}, "temperature": temp, **({"reasoning_effort": effort, "chat_template_kwargs": {"reasoning_effort": effort}} if effort != "none" else {})}
    t0 = time.time(); first = None; u = None
    with urllib.request.urlopen(urllib.request.Request(url + "/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=1800) as r:
        for line in r:
            s = line.decode().strip()
            if s.startswith("data:") and s != "data: [DONE]":
                d = json.loads(s[5:])
                if first is None and any((c.get("delta") or {}).get(k) for c in d.get("choices") or [] for k in ("content", "reasoning_content", "reasoning", "tool_calls")): first = time.time()
                if d.get("usage"): u = d["usage"]
    t1 = time.time()
    return {"prompt": u["prompt_tokens"], "out": u["completion_tokens"], "ttft": round(first - t0, 2),
            "prefill_tps": round(u["prompt_tokens"] / (first - t0), 1), "decode_tps": round((u["completion_tokens"] - 1) / (t1 - first), 1)}
CODE = "Write a Python module implementing an LRU cache class with get/put, type hints and docstrings, plus 5 pytest tests."
PROSE = "Write a 600-word story about a lighthouse keeper."
for i in range(reps):
    tag = f"{time.time()}"
    out = {"code": stream(CODE, 768), "prose": stream(PROSE, 768),
           "pp8k": stream(f"Run {tag}. " + filler(tag + "8", 8000) + "\nList three words from the text.", 32),
           "pp32k": stream(f"Run {tag}. " + filler(tag + "32", 32000) + "\nList three words from the text.", 32)}
    print(json.dumps(out), flush=True)
