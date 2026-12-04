"""Decode-only microbench: N identical requests started together, to show peak aggregate decode tok/s per N.

Synthetic and separate from agent-workload throughput. Each level sends N concurrent requests with the same
~2K-token seeded prompt and max_tokens=1024 (min_tokens/ignore_eos not assumed; actual completion tokens are recorded),
streamed, temperature 0 unless --temperature is given. Per request: TTFT, wall, completion tokens, decode tok/s
(completion / (wall - TTFT)). Per level: aggregate decode tok/s = sum completion tokens / (last end - first first-token),
and aggregate end-to-end tok/s = sum completion tokens / level wall. Before each level the server must be idle (its own
/health). Prompts are not stored (sha256 only). Energy not measured (unknown, never zero).

usage: decode_microbench.py ROOT ENDPOINT MODEL [--levels 1,2,4,8] [--temperature 0] [--repeats 1]
"""
import argparse
import hashlib
import json
import random
import threading
import time
import urllib.request
from pathlib import Path

WORDS = "amber basin cedar delta ember fjord granite harbor island juniper kestrel lagoon meadow".split()


def prompt(seed):
    rng = random.Random(seed)
    body = " ".join(rng.choice(WORDS) for _ in range(1500))
    return body + "\n\nWrite a long, detailed, continuous story (at least 1500 words) that uses many of the words above."


def health(endpoint):
    base = endpoint.rsplit("/v1", 1)[0]
    try:  # llama.cpp-style servers (Lucebox) expose load on /props; /health may be a bare ok
        with urllib.request.urlopen(base + "/props", timeout=10) as r:
            load = json.loads(r.read(1 << 20)).get("load")
        if isinstance(load, dict):
            return {"busy": bool(load.get("slots_busy")) or bool(load.get("waiting")), "in_flight": load.get("slots_busy")}
    except Exception:
        pass
    try:
        with urllib.request.urlopen(base + "/health", timeout=10) as r:
            return json.loads(r.read(1 << 20))
    except Exception:  # ds4-server: no load probe (only /v1/models); idleness unobservable on a dedicated, released box
        with urllib.request.urlopen(endpoint + "/models", timeout=10) as r:
            r.read(1 << 20)
        return {"idle": "unobservable (no load probe; dedicated box released to the executor)"}


EXTRA = {}


def one(endpoint, model, text, temperature, start_barrier, result):
    body = json.dumps({"model": model, "messages": [{"role": "user", "content": text}], "stream": True,
                       "stream_options": {"include_usage": True}, "max_tokens": 1024, "temperature": temperature,
                       "enable_thinking": False, **EXTRA}).encode()
    req = urllib.request.Request(endpoint + "/chat/completions", data=body, method="POST",
                                 headers={"content-type": "application/json"})
    start_barrier.wait()
    t0 = time.time()
    first, usage, chunks = None, None, 0
    try:
        with urllib.request.urlopen(req, timeout=1800) as resp:
            for raw in resp:
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:") or line == "data: [DONE]":
                    continue
                c = json.loads(line[5:])
                usage = c.get("usage") or usage
                for ch in c.get("choices") or []:
                    d = ch.get("delta") or {}
                    if (d.get("content") or d.get("reasoning_content")):
                        chunks += 1
                        if first is None:
                            first = time.time()
        t1 = time.time()
        ct = (usage or {}).get("completion_tokens")
        result.update({"startEpoch": t0, "firstTokenEpoch": first, "endEpoch": t1, "ttftSeconds": first - t0 if first else None,
                       "wallSeconds": t1 - t0, "completionTokens": ct, "promptTokens": (usage or {}).get("prompt_tokens"),
                       "decodeTokPerSec": ct / (t1 - first) if ct and first and t1 > first else None})
    except Exception as error:
        result["error"] = f"{type(error).__name__}: {str(error)[:200]}"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("endpoint")
    p.add_argument("model")
    p.add_argument("--levels", default="1,2,4,8")
    p.add_argument("--temperature", type=float, default=0.0)
    p.add_argument("--repeats", type=int, default=1)
    p.add_argument("--extra-body", default="{}", help="JSON merged into each request (e.g. ds4 thinking disabled)")
    a = p.parse_args()
    EXTRA.update(json.loads(a.extra_body))
    a.root.mkdir(parents=True, exist_ok=False)
    meta = {"endpoint": a.endpoint, "model": a.model, "temperature": a.temperature, "maxTokens": 1024,
            "scriptSha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "startedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "energy": "unknown (not measured)",
            "extraBody": EXTRA}
    (a.root / "microbench.json").write_text(json.dumps(meta, indent=1))
    for rep in range(1, a.repeats + 1):
        for n in [int(x) for x in a.levels.split(",")]:
            for _ in range(60):
                state = health(a.endpoint)
                if not state.get("busy") and state.get("in_flight", 0) in (0, None) and \
                        (state.get("slots") if isinstance(state.get("slots"), dict) else {}).get("in_use", 0) in (0, None):
                    break
                time.sleep(5)
            else:
                (a.root / f"level-n{n}-r{rep}.json").write_text(json.dumps({"skipped": "server not idle"}))
                continue
            text = prompt(f"mb-micro-{rep}")
            barrier, results = threading.Barrier(n), [{} for _ in range(n)]
            threads = [threading.Thread(target=one, args=(a.endpoint, a.model, text, a.temperature, barrier, results[i]))
                       for i in range(n)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
            ok = [r for r in results if "error" not in r and r.get("completionTokens")]
            total = sum(r["completionTokens"] for r in ok)
            level = {"streams": n, "repeat": rep, "promptSha256": hashlib.sha256(text.encode()).hexdigest(),
                     "requests": results, "completed": len(ok), "totalCompletionTokens": total}
            if ok:
                decode_span = max(r["endEpoch"] for r in ok) - min(r["firstTokenEpoch"] for r in ok)
                wall = max(r["endEpoch"] for r in ok) - min(r["startEpoch"] for r in ok)
                level.update({"aggregateDecodeTokPerSec": total / decode_span if decode_span > 0 else None,
                              "aggregateEndToEndTokPerSec": total / wall,
                              "medianPerRequestDecodeTokPerSec": sorted(r["decodeTokPerSec"] for r in ok)[len(ok) // 2],
                              "medianTtftSeconds": sorted(r["ttftSeconds"] for r in ok)[len(ok) // 2]})
            (a.root / f"level-n{n}-r{rep}.json").write_text(json.dumps(level, indent=1))
            print(json.dumps({k: level.get(k) for k in ("streams", "repeat", "completed", "totalCompletionTokens",
                                                         "aggregateDecodeTokPerSec", "medianPerRequestDecodeTokPerSec",
                                                         "medianTtftSeconds")}), flush=True)
            time.sleep(10)


if __name__ == "__main__":
    main()
