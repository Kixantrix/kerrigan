"""Greedy parity probe: fixed prompts at temperature 0, N=1 sequential then N=4 concurrent. usage: greedy_cmp.py URL OUT.json"""
import json, sys, threading, time, urllib.request
url, out = sys.argv[1], sys.argv[2]
P = ["Explain in three sentences why the sky is blue.",
     "Write a Python function that returns the n-th Fibonacci number iteratively, with a docstring.",
     "List the first ten prime numbers and their sum.",
     "Translate to French: The quick brown fox jumps over the lazy dog because it is late for dinner."]
def ask(p, effort):
    body = {"model": "nemochonk-nano-95b-a7b-preview", "messages": [{"role": "user", "content": p}], "max_tokens": 320,
            "temperature": 0.0, "reasoning_effort": effort}
    t = time.time()
    r = json.load(urllib.request.urlopen(urllib.request.Request(url + "/chat/completions", json.dumps(body).encode(),
                                                                  {"Content-Type": "application/json"}), timeout=900))
    m = r["choices"][0]["message"]
    return {"content": m.get("content"), "reasoning": m.get("reasoning_content"), "usage": r.get("usage"), "s": round(time.time() - t, 2)}
res = {"n1": [], "n4": [None] * len(P)}
for p in P: res["n1"].append(ask(p, "low"))
def w(i): res["n4"][i] = ask(P[i], "low")
th = [threading.Thread(target=w, args=(i,)) for i in range(len(P))]; [t.start() for t in th]; [t.join() for t in th]
json.dump(res, open(out, "w"), indent=1)
for k in ("n1", "n4"):
    print(k, [(r["usage"]["completion_tokens"], r["s"]) for r in res[k]])
print("n1==n4:", [res["n1"][i]["content"] == res["n4"][i]["content"] and res["n1"][i]["reasoning"] == res["n4"][i]["reasoning"] for i in range(len(P))])
