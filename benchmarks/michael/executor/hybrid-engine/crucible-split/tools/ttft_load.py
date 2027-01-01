"""TTFT under load: BG background streams decode continuously (ignore_eos); the probe stream sends, per size,
a cold unique prompt (~WORDS words, ~2 tokens/word) then a warm follow-up (same prefix + ~1.3K new tokens, the
agent-turn shape from H4). Reports TTFT (first streamed token), prompt/cached tokens and background decode tok/s.
usage: ttft_load.py URL MODEL BG WORDS [WORDS ...] -> JSON lines"""
import json, random, sys, threading, time, urllib.request, uuid
url, model, bg = sys.argv[1], sys.argv[2], int(sys.argv[3]); sizes = [int(w) for w in sys.argv[4:]]
W = "alpha beta gamma delta river stone cloud forest engine signal matrix vector kernel buffer packet lantern harbor copper violet".split()
def text(seed, n): r = random.Random(seed); return " ".join(r.choice(W) + str(r.randint(0, 99)) for _ in range(n))
def stream(prompt, max_tokens, on_token=None, stop=None):
    body = {"model": model, "messages": [{"role": "user", "content": prompt}], "max_tokens": max_tokens, "stream": True,
            "ignore_eos": True, "stream_options": {"include_usage": True}, "reasoning_effort": "low", "temperature": 0.0}
    t0 = time.time(); first = None; usage = None
    with urllib.request.urlopen(urllib.request.Request(url + "/chat/completions", json.dumps(body).encode(),
                                                       {"Content-Type": "application/json"}), timeout=3600) as r:
        for line in r:
            line = line.strip()
            if not line.startswith(b"data:") or line == b"data: [DONE]": continue
            j = json.loads(line[5:])
            if j.get("usage"): usage = j["usage"]
            for c in j.get("choices") or []:
                d = c.get("delta") or {}
                if d.get("content") or d.get("reasoning_content") or d.get("reasoning"):
                    if first is None: first = time.time() - t0
                    if on_token: on_token()
            if stop is not None and stop.is_set(): break
    return first, usage, time.time() - t0
stop = threading.Event(); count = [0]; lock = threading.Lock()
def tick():
    with lock: count[0] += 1
def bg_loop(i):
    k = 0
    while not stop.is_set():
        try: stream(f"bg {i}.{k} " + text(900 + i, 700) + "\nWrite a long story.", 4096, tick, stop)
        except Exception as e: print(json.dumps({"bg_error": str(e)}), flush=True); time.sleep(1)
        k += 1
th = [threading.Thread(target=bg_loop, args=(i,), daemon=True) for i in range(bg)]; [t.start() for t in th]
time.sleep(15 if bg else 0)
for w in sizes:
    tag = uuid.uuid4().hex
    prefix = tag + " " + text(hash(tag) & 0xffff, w)
    for phase, prompt in (("cold", prefix + "\nSummarize."), ("warm", prefix + "\nSummarize.\n" + text(77, 650) + "\nNow list the numbers.")):
        with lock: c0 = count[0]
        t0 = time.time(); ttft, usage, s = stream(prompt, 8)
        with lock: c1 = count[0]
        det = (usage or {}).get("prompt_tokens_details") or {}
        print(json.dumps({"bg": bg, "words": w, "phase": phase, "ttft_s": round(ttft or s, 3), "prompt_tokens": (usage or {}).get("prompt_tokens"),
                          "cached_tokens": det.get("cached_tokens"), "bg_decode_tps": round((c1 - c0) / (time.time() - t0), 1) if bg else None}), flush=True)
stop.set()
