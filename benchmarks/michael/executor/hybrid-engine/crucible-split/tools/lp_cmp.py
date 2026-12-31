"""Decode logprob probe: greedy, max 200 tokens, top-5 logprobs per position. usage: lp_cmp.py URL OUT.json | lp_cmp.py --cmp A.json B.json"""
import json, sys, urllib.request
P = ["Explain in three sentences why the sky is blue.", "Write a Python function that returns the n-th Fibonacci number iteratively, with a docstring.",
     "List the first ten prime numbers and their sum.", "Describe how a hash map handles collisions.",
     "What causes the seasons on Earth?", "Write a haiku about compilers.", "Summarize the plot of Romeo and Juliet in four sentences.",
     "Give three tips for writing clear technical documentation."]
if sys.argv[1] == "--cmp":
    a, b = json.load(open(sys.argv[2])), json.load(open(sys.argv[3]))
    tot = agree_pos = 0; dmax = 0.0; dsum = 0.0; n = 0; first_div = []
    for x, y in zip(a, b):
        k = 0
        for p, q in zip(x, y):
            if p["token"] != q["token"]: break
            d = abs(p["logprob"] - q["logprob"]); dmax = max(dmax, d); dsum += d; n += 1
            ta = {t["token"]: t["logprob"] for t in p["top"]}; tb = {t["token"]: t["logprob"] for t in q["top"]}
            for t in ta.keys() & tb.keys(): dmax = max(dmax, abs(ta[t] - tb[t]))
            k += 1
        first_div.append(k)
    print(json.dumps({"positions_compared": n, "chosen_logprob_mean_abs_diff": round(dsum / max(n, 1), 5),
                      "max_abs_logprob_diff_top5": round(dmax, 4), "first_divergence_per_prompt": first_div}))
    sys.exit()
url, out = sys.argv[1], sys.argv[2]; res = []
for p in P:
    body = {"model": "nemochonk-nano-95b-a7b-preview", "messages": [{"role": "user", "content": p}], "max_tokens": 200,
            "temperature": 0.0, "reasoning_effort": "low", "logprobs": True, "top_logprobs": 5}
    r = json.load(urllib.request.urlopen(urllib.request.Request(url + "/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=900))
    lp = (r["choices"][0].get("logprobs") or {}).get("content") or []
    res.append([{"token": t["token"], "logprob": t["logprob"], "top": t.get("top_logprobs", [])} for t in lp])
json.dump(res, open(out, "w")); print("positions", [len(x) for x in res])
