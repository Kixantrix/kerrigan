"""Context-depth probe: quality and speed versus total prompt length on one remote OpenAI-compatible server.

Synthetic, deterministic prompts (seeded) at each target depth, sequential (concurrency 1):
  * retrieval: 8 "vault code" facts spread evenly through seeded filler; the reply must be a JSON object
    mapping each vault to its code. Score = exact matches / 8.
  * code-edit: one target function buried mid-way in a long generated Python module; the reply must be the
    edited function. Scored by comparing the parsed AST with the expected AST (ast.parse only; nothing is
    ever executed).
Measured per request: server-reported prompt/completion/reasoning tokens, TTFT (first streamed delta of any kind),
wall time, client-side prefill tok/s (prompt tokens / TTFT) and decode tok/s (completion tokens / (wall - TTFT)),
plus the server's own timings block when it sends one. Energy is not measured (unknown, never zero).
Prompts are not stored (only seed, depth and sha256); every attempt is persisted.

usage: context_depth_probe.py ROOT ENDPOINT MODEL [--depths 32768,131072,...] [--timeout 3600]
"""
import argparse
import ast
import hashlib
import json
import os
import random
import re
import time
import urllib.request
from pathlib import Path

WORDS = ("amber basin cedar delta ember fjord granite harbor island juniper kestrel lagoon meadow nectar orchard "
         "pebble quarry ridge summit thicket upland valley willow yarrow zephyr anchor beacon canyon dune estuary "
         "forest glacier hollow inlet jetty knoll ledge marsh notch oasis prairie quay reef shoal tundra").split()
CHARS_PER_TOKEN = 4.0  # planning estimate only; the server-reported prompt_tokens is what gets recorded


def filler(rng, chars):
    out, size = [], 0
    while size < chars:
        sentence = " ".join(rng.choice(WORDS) for _ in range(rng.randint(8, 16))).capitalize() + ". "
        out.append(sentence)
        size += len(sentence)
    return "".join(out)[:chars]


def retrieval_prompt(depth, seed):
    rng = random.Random(f"retrieval-{seed}-{depth}")
    vaults = {f"vault-{rng.choice(WORDS)}-{i}": f"{rng.randint(0, 999999):06d}" for i in range(8)}
    body_chars = int(depth * CHARS_PER_TOKEN) - 1200
    chunk = body_chars // 9
    parts = []
    for name, code in vaults.items():
        parts.append(filler(rng, chunk))
        parts.append(f"\nRecord: the access code for {name} is {code}.\n")
    parts.append(filler(rng, chunk))
    question = ("Return ONLY a JSON object mapping each of these vault names to its 6-digit access code as a string: "
                + ", ".join(vaults) + ".")
    return "".join(parts) + "\n\n" + question, vaults


def score_retrieval(reply, vaults):
    match = re.search(r"\{.*\}", reply or "", re.S)
    try:
        got = json.loads(match.group(0)) if match else {}
    except ValueError:
        got = {}
    hits = sum(1 for k, v in vaults.items() if isinstance(got, dict) and str(got.get(k, "")).strip() == v)
    return {"correct": hits, "total": len(vaults), "accuracy": hits / len(vaults)}


TARGET = '''def compute_tariff(units, rate, discount):
    subtotal = units * rate
    reduced = subtotal - discount
    return max(reduced, 0)
'''
EXPECTED = '''def compute_tariff(units, rate, discount):
    subtotal = units * rate
    reduced = subtotal - discount * 2
    return max(round(reduced, 2), 0)
'''


CODE_CHARS_PER_TOKEN = CHARS_PER_TOKEN  # measured 2.73 on Halogen Qwen3.8 (mbr5-ctx-depth-fn-1m); settable per run


def code_prompt(depth, seed):
    rng = random.Random(f"code-{seed}-{depth}")
    body_chars = int(depth * CODE_CHARS_PER_TOKEN) - 1500
    funcs, size, i = [], 0, 0
    while size < body_chars:
        a, b = rng.randint(2, 97), rng.randint(1, 999)
        f = f"def helper_{i:06d}(x):\n    \"\"\"{filler(rng, 60)}\"\"\"\n    return x * {a} + {b}\n\n"
        funcs.append(f)
        size += len(f)
        i += 1
    funcs.insert(len(funcs) // 2, TARGET + "\n")
    task = ("In the module above, edit only compute_tariff: the discount must be applied twice "
            "(subtract discount * 2), and the value passed to max must be round(reduced, 2). "
            "Return ONLY the complete edited compute_tariff function in one ```python code block.")
    return "# module: generated\n\n" + "".join(funcs) + "\n\n" + task


def score_code(reply):
    block = re.search(r"```(?:python)?\n(.*?)```", reply or "", re.S)
    source = block.group(1) if block else (reply or "")
    try:
        tree = ast.parse(source)
        fn = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "compute_tariff"]
        ok = bool(fn) and ast.dump(fn[0]) == ast.dump(ast.parse(EXPECTED).body[0])
        return {"parsed": True, "exact": ok}
    except SyntaxError:
        return {"parsed": False, "exact": False}


def health(endpoint):
    base = endpoint.rsplit("/v1", 1)[0]
    try:
        with urllib.request.urlopen(base + "/health", timeout=10) as r:
            raw = r.read(1 << 20)
    except Exception:
        raw = b""
    try:
        state = json.loads(raw)
    except ValueError:
        state = None
    if isinstance(state, dict) and ("in_flight" in state or "busy" in state):
        return state
    # Lucebox: /health is a bare ok; idleness comes from /props load
    try:
        with urllib.request.urlopen(base + "/props", timeout=10) as r:
            load = (json.loads(r.read(1 << 22)) or {}).get("load") or {}
    except Exception:  # ds4-server: no load probe; idleness unobservable on a dedicated, released box
        return {"busy": None, "in_flight": None, "queued": None, "slots": None}
    return {"busy": bool(load.get("slots_busy") or load.get("waiting")), "in_flight": load.get("slots_busy"),
            "queued": load.get("waiting"), "slots": load.get("slots")}


OMIT_EFFORT = False
EFFORT = "medium"


def stream_request(endpoint, model, prompt, timeout, request_id):
    body = json.dumps({"model": model, "messages": [{"role": "user", "content": prompt}], "stream": True,
                       "stream_options": {"include_usage": True}, "max_tokens": 8192, "temperature": 0,
                       "enable_thinking": True, **({} if OMIT_EFFORT else {"reasoning_effort": EFFORT})}).encode()
    req = urllib.request.Request(endpoint + "/chat/completions", data=body, method="POST",
                                 headers={"content-type": "application/json", "x-request-id": request_id})
    start = time.monotonic()
    ttft, content, reasoning, usage, timings, finish = None, [], [], None, None, None
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        for raw in resp:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:") or line == "data: [DONE]":
                continue
            chunk = json.loads(line[5:])
            usage = chunk.get("usage") or usage
            timings = chunk.get("timings") or timings
            for choice in chunk.get("choices") or []:
                delta = choice.get("delta") or {}
                if (delta.get("content") or delta.get("reasoning_content")) and ttft is None:
                    ttft = time.monotonic() - start
                content.append(delta.get("content") or "")
                reasoning.append(delta.get("reasoning_content") or "")
                finish = choice.get("finish_reason") or finish
    wall = time.monotonic() - start
    return {"reply": "".join(content), "reasoningChars": len("".join(reasoning)), "ttftSeconds": ttft,
            "wallSeconds": wall, "usage": usage, "serverTimings": timings, "finishReason": finish}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("endpoint")
    p.add_argument("model")
    p.add_argument("--depths", default="32768,131072,262144,524288,1000000")
    p.add_argument("--timeout", type=float, default=3600)
    p.add_argument("--seed", default="mb-ctx-1")
    p.add_argument("--kinds", default="retrieval,code-edit")
    p.add_argument("--code-chars-per-token", type=float, default=CHARS_PER_TOKEN)
    p.add_argument("--omit-effort", action="store_true", help="do not send reasoning_effort (template rejects medium)")
    p.add_argument("--effort", default="medium", help="reasoning_effort to send (default medium)")
    a = p.parse_args()
    global CODE_CHARS_PER_TOKEN, OMIT_EFFORT, EFFORT
    OMIT_EFFORT = a.omit_effort
    EFFORT = a.effort
    CODE_CHARS_PER_TOKEN = a.code_chars_per_token
    a.root.mkdir(parents=True, exist_ok=False)
    meta = {"endpoint": a.endpoint, "model": a.model, "seed": a.seed, "timeoutSeconds": a.timeout,
            "probeSha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "concurrency": 1,
            "energy": "unknown (not measured)", "kinds": a.kinds, "omitReasoningEffort": a.omit_effort, "reasoningEffort": None if a.omit_effort else a.effort, "codeCharsPerToken": a.code_chars_per_token, "startedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    (a.root / "probe.json").write_text(json.dumps(meta, indent=1))
    n = 0
    for depth in [int(d) for d in a.depths.split(",")]:
        for kind in a.kinds.split(","):
            n += 1
            prompt, vaults = retrieval_prompt(depth, a.seed) if kind == "retrieval" else (code_prompt(depth, a.seed), None)
            rec = {"n": n, "kind": kind, "targetTokens": depth, "promptChars": len(prompt),
                   "promptSha256": hashlib.sha256(prompt.encode()).hexdigest()}
            try:
                state = health(a.endpoint)
                rec["healthBefore"] = {k: state.get(k) for k in ("busy", "in_flight", "queued", "slots")}
                if state.get("in_flight") not in (0, None) or state.get("busy") is True:
                    rec["skipped"] = "server busy before request (not owned)"
                else:
                    result = stream_request(a.endpoint, a.model, prompt, a.timeout, f"mb-ctx-{a.seed}-{n}")
                    rec.update({k: v for k, v in result.items() if k != "reply"})
                    rec["score"] = score_retrieval(result["reply"], vaults) if kind == "retrieval" else score_code(result["reply"])
                    rec["replySha256"] = hashlib.sha256(result["reply"].encode()).hexdigest()
                    rec["replyHead"] = result["reply"][:600]
                    u = result["usage"] or {}
                    pt, ct = u.get("prompt_tokens"), u.get("completion_tokens")
                    t = result["ttftSeconds"]
                    rec["prefillTokPerSec"] = pt / t if pt and t else None
                    rec["decodeTokPerSec"] = ct / (result["wallSeconds"] - t) if ct and t and result["wallSeconds"] > t else None
            except Exception as error:  # preserved; one depth never stops the probe
                rec["error"] = f"{type(error).__name__}: {str(error)[:300]}"
            (a.root / f"attempt-{n:02d}.json").write_text(json.dumps(rec, indent=1))
            print(json.dumps({k: rec.get(k) for k in ("n", "kind", "targetTokens", "score", "ttftSeconds",
                                                      "prefillTokPerSec", "decodeTokPerSec", "error", "skipped")}),
                  flush=True)


if __name__ == "__main__":
    main()
