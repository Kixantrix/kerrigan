"""Long-prompt next-token logprobs (prefill path at depth): seeded ~WORDS-word prompt per seed, /v1/completions,
max_tokens 1, temperature 0, top-20 logprobs. usage: lplong.py URL OUT WORDS [SEEDS] | lplong.py --cmp A B"""
import json, random, sys, urllib.request
if sys.argv[1] == "--cmp":
    a, b = json.load(open(sys.argv[2])), json.load(open(sys.argv[3]))
    for x, y in zip(a, b):
        ta, tb = x["top"], y["top"]; ka, kb = max(ta, key=ta.get), max(tb, key=tb.get)
        common = set(ta) & set(tb)
        print(json.dumps({"words": x["words"], "seed": x["seed"], "top1_a": ka, "top1_b": kb, "top1_match": ka == kb, "top20_overlap": len(common),
                          "max_abs_logprob_diff_common": round(max(abs(ta[t] - tb[t]) for t in common), 4) if common else None}))
    sys.exit()
url, out, words = sys.argv[1], sys.argv[2], int(sys.argv[3]); seeds = int(sys.argv[4]) if len(sys.argv) > 4 else 3
W = "the a of to and in is it that was for on are with as his they be at one have this from or had by word but what some".split()
res = []
for s in range(seeds):
    r = random.Random(1234 + s)
    key = f"The secret code for seed {s} is {r.randint(100000, 999999)}."
    body_words = [r.choice(W) for _ in range(words)]
    body_words.insert(r.randint(0, words), key)
    prompt = " ".join(body_words) + f"\n\nQuestion: what is the secret code for seed {s}? Answer: The secret code for seed {s} is"
    body = {"model": "nemochonk-nano-95b-a7b-preview", "prompt": prompt, "max_tokens": 1, "temperature": 0.0, "logprobs": True, "top_logprobs": 20}
    j = json.load(urllib.request.urlopen(urllib.request.Request(url + "/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=3600))
    top = {str(t["token_id"]): t["logprob"] for t in j["choices"][0]["logprobs"]["content"][0]["top_logprobs"]}
    res.append({"words": words, "seed": s, "prompt_tokens": j["usage"]["prompt_tokens"], "top": top})
    print(json.dumps({"seed": s, "prompt_tokens": j["usage"]["prompt_tokens"], "top1": max(top, key=top.get) if top else None}), flush=True)
json.dump(res, open(out, "w"))
