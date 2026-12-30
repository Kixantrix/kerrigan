import json, sys, urllib.request, random
E = "http://127.0.0.1:8750/v1/chat/completions"
random.seed(7)
words = "alpha beta gamma delta river stone cloud forest engine signal matrix vector kernel buffer packet".split()
filler = " ".join(random.choice(words) for _ in range(6000))
code = "Write a Python module implementing an LRU cache class with get/put, type hints and docstrings, plus 5 pytest tests."
out = {}
for label, prompt, n in (("pp8k", filler + "\nSummarise the text above in one sentence.", 64), ("tg_code", code, 768),
                         ("tg_prose", "Write a 600-word story about a lighthouse keeper.", 768)):
    body = {"model": "muse-glimmer-1.5", "messages": [{"role": "user", "content": prompt}], "max_tokens": n, "cache_prompt": False,
            "chat_template_kwargs": {"reasoning_effort": "low"}}
    r = json.loads(urllib.request.urlopen(urllib.request.Request(E, json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=1800).read())
    t = r["timings"]; out[label] = {k: round(t.get(k, 0), 2) for k in ("prompt_n", "prompt_per_second", "predicted_n", "predicted_per_second", "draft_n", "draft_n_accepted")}
print(json.dumps(out))
