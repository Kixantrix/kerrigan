import json, time, urllib.request, random
E = "http://127.0.0.1:8751/v1/chat/completions"
random.seed(7)
words = "alpha beta gamma delta river stone cloud forest engine signal matrix vector kernel buffer packet".split()
filler = " ".join(random.choice(words) for _ in range(6000))
code = "Write a Python module implementing an LRU cache class with get/put, type hints and docstrings, plus 5 pytest tests."
out = {}
for label, prompt, n in (("pp8k", filler + "\nSummarise the text above in one sentence.", 64), ("tg_code", code, 768),
                         ("tg_prose", "Write a 600-word story about a lighthouse keeper.", 768)):
    body = {"model": "glimmer", "messages": [{"role": "user", "content": prompt}], "max_tokens": n, "stream": True,
            "stream_options": {"include_usage": True}, "chat_template_kwargs": {"reasoning_effort": "low"}, "ignore_eos": True,
            "temperature": 1.0, "top_p": 0.95, "top_k": 64}
    t0 = time.time(); first = None; usage = None
    with urllib.request.urlopen(urllib.request.Request(E, json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=1800) as r:
        for line in r:
            line = line.decode().strip()
            if not line.startswith("data:") or line == "data: [DONE]": continue
            d = json.loads(line[5:])
            if d.get("choices") and first is None: first = time.time()
            if d.get("usage"): usage = d["usage"]
    t1 = time.time()
    out[label] = {"prompt_n": usage["prompt_tokens"], "ttft_s": round(first - t0, 2), "prefill_tps": round(usage["prompt_tokens"] / (first - t0), 1),
                  "predicted_n": usage["completion_tokens"], "decode_tps": round((usage["completion_tokens"] - 1) / (t1 - first), 1)}
print(json.dumps(out))
