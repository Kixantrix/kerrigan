"""Decode speed of resumed retention sessions: re-sends tc_retention.py session i's prompt with a 512-token
ignore_eos decode. usage: resume_decode.py URL WORDS I [I ...]"""
import json, random, sys, time, urllib.request
url, words = sys.argv[1], int(sys.argv[2])
W = "amber basin cedar delta ember fjord granite harbor island juniper kestrel lagoon meadow nectar orchard pebble".split()
for i in map(int, sys.argv[3:]):
    r = random.Random(7000 + i)
    prompt = f"Session {i}. " + " ".join(r.choice(W) for _ in range(words)) + "\n\nReply with the single word: ok"
    body = {"model": "nemochonk-nano-95b-a7b-preview", "messages": [{"role": "user", "content": prompt}], "max_tokens": 512,
            "ignore_eos": True, "stream": True, "temperature": 0.0, "reasoning_effort": "none", "stream_options": {"include_usage": True}}
    t0 = time.time(); first = None; usage = None
    with urllib.request.urlopen(urllib.request.Request(url + "/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=3600) as resp:
        for line in resp:
            s = line.decode().strip()
            if s.startswith("data:") and s != "data: [DONE]":
                d = json.loads(s[5:])
                if d.get("choices") and first is None: first = time.time()
                if d.get("usage"): usage = d["usage"]
    t1 = time.time()
    print(json.dumps({"session": i, "ttft_s": round(first - t0, 3), "cached": (usage.get("prompt_tokens_details") or {}).get("cached_tokens"),
                      "prompt": usage["prompt_tokens"], "decode_tps": round((usage["completion_tokens"] - 1) / (t1 - first), 1)}), flush=True)
