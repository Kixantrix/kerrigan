"""128K follow-up TTFT check: python3 followup.py URL MODEL CTX. Cold turn on a seeded ~CTX-token prefix, then +1.3K new tokens (prefix cache)."""
import json, sys, time, urllib.request, random
url, model, ctx = sys.argv[1], sys.argv[2], int(sys.argv[3])
W = "alpha beta gamma delta river stone cloud forest engine signal matrix vector kernel buffer packet lantern harbor copper violet".split()
def text(seed, n): r = random.Random(seed); return " ".join(r.choice(W) for _ in range(n))
def stream(p):
    body = {"model": model, "messages": [{"role": "user", "content": p}], "max_tokens": 128, "stream": True, "stream_options": {"include_usage": True},
            "temperature": 0.0, "reasoning_effort": "low", "chat_template_kwargs": {"reasoning_effort": "low"}}
    t0 = time.time(); first = None; u = None
    with urllib.request.urlopen(urllib.request.Request(url + "/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=3600) as r:
        for line in r:
            s = line.decode().strip()
            if s.startswith("data:") and s != "data: [DONE]":
                d = json.loads(s[5:])
                if first is None and any((c.get("delta") or {}).get(k) for c in d.get("choices") or [] for k in ("content", "reasoning_content", "reasoning", "tool_calls")): first = time.time()
                if d.get("usage"): u = d["usage"]
    t1 = time.time()
    return {"prompt": u.get("prompt_tokens"), "ttft": round(first - t0, 2), "prefill_tps": round(u.get("prompt_tokens", 0) / (first - t0), 1),
            "decode_tps": round((u.get("completion_tokens", 1) - 1) / max(1e-6, t1 - first), 1)}
tag = str(time.time()); pre = f"[s {tag}] " + text(tag, ctx); q = "\nList three words that appear in the text above."
print(json.dumps({"cold": stream(pre + q), "follow": stream(pre + "\n" + text(tag + "n", 1300) + q)}))
