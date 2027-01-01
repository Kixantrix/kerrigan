"""Greedy continuation two ways on /v1/completions: (a) one call, max_tokens N, spec 0; (b) N calls of max_tokens 1 (prefill path)."""
import json, sys, urllib.request
url = sys.argv[1]; N = int(sys.argv[2]); prompt = "The first ten prime numbers are"
def call(p, n):
    body = {"model": "nemochonk-nano-95b-a7b-preview", "prompt": p, "max_tokens": n, "temperature": 0.0, "spec": 0}
    return json.load(urllib.request.urlopen(urllib.request.Request(url + "/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=900))["choices"][0]["text"]
a = call(prompt, N)
b = ""
for _ in range(N): b += call(prompt + b, 1)
print("decode :", repr(a)); print("stepped:", repr(b))
