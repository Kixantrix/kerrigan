"""Glimmer (Paiton, R9700) context x concurrency with prefix reuse. Each stream gets its own seeded ~N-token prefix (~1 token/word);
cold turn = prefix + question; follow-up turn = prefix + ~1.3K new tokens + question (prefix cached). 256 output tokens, ignore_eos,
reasoning_effort low, greedy. usage: ctx_conc.py N CTX [N CTX ...]"""
import json, sys, threading, time, urllib.request, random
E = "http://100.102.141.104:8790/v1/chat/completions"
W = "alpha beta gamma delta river stone cloud forest engine signal matrix vector kernel buffer packet lantern harbor copper violet".split()

def text(seed, n): r = random.Random(seed); return " ".join(r.choice(W) for _ in range(n))

def stream(prompt, n=256):
    body = {"model": "nemochonk-nano-95b-a7b-preview", "messages": [{"role": "user", "content": prompt}], "max_tokens": n, "stream": True, "ignore_eos": True,
            "stream_options": {"include_usage": True}, "reasoning_effort": "low", "temperature": 0.0}
    t0 = time.time(); first = None; usage = None
    with urllib.request.urlopen(urllib.request.Request(E, json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=3600) as r:
        for line in r:
            s = line.decode().strip()
            if s.startswith("data:") and s != "data: [DONE]":
                d = json.loads(s[5:])
                if d.get("choices") and first is None: first = time.time()
                if d.get("usage"): usage = d["usage"]
    t1 = time.time()
    return {"prompt": usage["prompt_tokens"], "cached": (usage.get("prompt_tokens_details") or {}).get("cached_tokens"),
            "ttft": round(first - t0, 2), "decode_tps": round((usage["completion_tokens"] - 1) / (t1 - first), 1), "wall": round(t1 - t0, 1)}

def turn(n, ctx, follow, tag):
    res = [None] * n
    def one(i):
        pre = f"[session {tag}-{i}] " + text(f"{tag}-{i}", ctx)
        q = "\nList three words that appear in the text above."
        p = pre + (("\n" + text(f"{tag}-{i}-new", 1300)) if follow else "") + q
        try: res[i] = stream(p)
        except Exception as e: res[i] = {"error": str(e)[:200]}
    ts = [threading.Thread(target=one, args=(i,)) for i in range(n)]; t0 = time.time()
    [t.start() for t in ts]; [t.join() for t in ts]
    ok = [r for r in res if "error" not in r]
    return {"n": n, "ctx": ctx, "follow": follow, "wall": round(time.time() - t0, 1), "ok": len(ok),
            "agg_decode_tps": round(sum(r["decode_tps"] for r in ok), 1) if ok else None,
            "per_stream_decode_tps": [r["decode_tps"] for r in ok], "ttft": [r["ttft"] for r in ok],
            "prompt": [r["prompt"] for r in ok], "cached": [r["cached"] for r in ok], "errors": [r for r in res if "error" in r]}

args = sys.argv[1:]; tag0 = str(int(time.time()))
for n, ctx in zip(args[::2], args[1::2]):
    n, ctx = int(n), int(ctx); tag = f"{tag0}-{n}-{ctx}"
    for follow in (False, True):
        print(json.dumps(turn(n, ctx, follow, tag)), flush=True)
