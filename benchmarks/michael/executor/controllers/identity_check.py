"""Greedy identity spot-check: 3 fixed prompts at temperature 0, thinking off, max_tokens 256; store reply sha256 + text."""
import hashlib, json, sys, urllib.request
from pathlib import Path
root, endpoint, model = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
root.mkdir(parents=True, exist_ok=False)
P = ["Write a Python function that returns the n-th Fibonacci number iteratively, with a docstring.",
     "Explain in three sentences why the sky is blue.",
     "List five prime numbers greater than 100 and say how you checked each one."]
out = []
for i, p in enumerate(P, 1):
    body = {"model": model, "messages": [{"role": "user", "content": p}], "max_tokens": 256, "temperature": 0,
            "enable_thinking": False, "chat_template_kwargs": {"enable_thinking": False}}
    req = urllib.request.Request(endpoint + "/chat/completions", data=json.dumps(body).encode(), method="POST",
                                 headers={"content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        d = json.loads(r.read())
    t = d["choices"][0]["message"].get("content") or ""
    out.append({"n": i, "promptSha256": hashlib.sha256(p.encode()).hexdigest(), "replySha256": hashlib.sha256(t.encode()).hexdigest(),
                "reply": t, "usage": d.get("usage"), "finish": d["choices"][0].get("finish_reason")})
    print(i, out[-1]["replySha256"][:16], (d.get("usage") or {}).get("completion_tokens"))
(root / "identity.json").write_text(json.dumps(out, indent=1))
