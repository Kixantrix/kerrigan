"""Next-token top-20 logprobs after prefill via /v1/completions (max_tokens 1). usage: lp1.py URL OUT.json | lp1.py --cmp A B"""
import json, sys, urllib.request
P = ["The first ten prime numbers are", "The sky appears blue because", "def fibonacci(n):\n    \"\"\"Return the n-th Fibonacci number.\"\"\"\n",
     "The seasons on Earth are caused by", "In 1969, the first humans to walk on the Moon were", "A hash map handles collisions by",
     "Romeo and Juliet is a tragedy about", "To write clear technical documentation, you should"]
if sys.argv[1] == "--cmp":
    a, b = json.load(open(sys.argv[2])), json.load(open(sys.argv[3]))
    for x, y in zip(a, b):
        ta = {t["token_id"]: t["logprob"] for t in x}; tb = {t["token_id"]: t["logprob"] for t in y}
        common = ta.keys() & tb.keys()
        md = max((abs(ta[t] - tb[t]) for t in common), default=None)
        print(json.dumps({"top_a": max(ta, key=ta.get), "top_b": max(tb, key=tb.get), "top20_overlap": len(common),
                          "max_abs_logprob_diff_common": round(md, 4) if md is not None else None}))
    sys.exit()
url, out = sys.argv[1], sys.argv[2]; res = []
for p in P:
    body = {"model": "nemochonk-nano-95b-a7b-preview", "prompt": p, "max_tokens": 1, "temperature": 0.0, "logprobs": True, "top_logprobs": 20}
    r = json.load(urllib.request.urlopen(urllib.request.Request(url + "/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=900))
    res.append(r["choices"][0]["logprobs"]["content"][0]["top_logprobs"])
json.dump(res, open(out, "w")); print("ok")
