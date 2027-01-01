"""Track C retention: KV bytes/token from GTT deltas and warm-session capacity/resume latency on a fresh Crucible.
usage: tc_retention.py URL MODEL SESSIONS WORDS -> JSON lines (phase cold/resume per session)."""
import json, random, sys, time, urllib.request

url, model, sessions, words = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
W = "amber basin cedar delta ember fjord granite harbor island juniper kestrel lagoon meadow nectar orchard pebble".split()


def gtt():
    return int(open("/sys/class/drm/card2/device/mem_info_gtt_used").read()) // 2**20


def prompt(i):
    r = random.Random(7000 + i)
    return f"Session {i}. " + " ".join(r.choice(W) for _ in range(words)) + "\n\nReply with the single word: ok"


def ask(i):
    body = {"model": model, "messages": [{"role": "user", "content": prompt(i)}], "max_tokens": 16, "stream": True,
            "temperature": 0.0, "reasoning_effort": "none", "stream_options": {"include_usage": True}}
    t0 = time.time(); first = None; usage = None
    req = urllib.request.Request(url + "/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=3600) as resp:
        for line in resp:
            s = line.decode().strip()
            if s.startswith("data:") and s != "data: [DONE]":
                d = json.loads(s[5:])
                if d.get("choices") and first is None: first = time.time()
                if d.get("usage"): usage = d["usage"]
    return {"ttft_s": round(first - t0, 2), "prompt_tokens": usage["prompt_tokens"],
            "cached_tokens": (usage.get("prompt_tokens_details") or {}).get("cached_tokens")}


print(json.dumps({"phase": "baseline", "gttMiB": gtt()}), flush=True)
for phase in ("cold", "resume"):
    for i in range(sessions):
        before = gtt(); r = ask(i); time.sleep(2); after = gtt()
        print(json.dumps({"phase": phase, "session": i, **r, "gttBeforeMiB": before, "gttAfterMiB": after,
                          "deltaMiB": after - before}), flush=True)
