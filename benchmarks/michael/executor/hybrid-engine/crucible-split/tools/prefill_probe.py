"""Prefill probe: one unique random prompt of ~WORDS words, max_tokens 1; reports prompt tokens / TTFT. usage: prefill_probe.py URL WORDS"""
import json, random, sys, time, urllib.request, uuid
url, words = sys.argv[1], int(sys.argv[2])
r = random.Random(uuid.uuid4().int)
W = "alpha beta gamma delta river stone cloud forest engine signal matrix vector kernel buffer packet lantern harbor copper violet".split()
prompt = uuid.uuid4().hex + " " + " ".join(r.choice(W) + str(r.randint(0, 99)) for _ in range(words)) + "\nSummarize."
body = {"model": "nemochonk-nano-95b-a7b-preview", "messages": [{"role": "user", "content": prompt}], "max_tokens": 1, "temperature": 0.0, "reasoning_effort": "low"}
t = time.time()
u = json.load(urllib.request.urlopen(urllib.request.Request(url + "/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=1800))["usage"]
dt = time.time() - t
print(json.dumps({"prompt_tokens": u["prompt_tokens"], "s": round(dt, 2), "prefill_tps": round(u["prompt_tokens"] / dt, 1)}))
