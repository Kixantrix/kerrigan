"""Build benchmarks/michael/curriculum/MBR5-prefill-decode-probe.json from fixed-depth probe roots (8K/32K/64K)."""
import hashlib, json, sys
from pathlib import Path

S = Path("/Users/mvh/.copilot/session-state/a45ee9a4-394e-4af7-afba-d8f78ae19672/files/local-mxc")
SERVERS = {
    "ai01-halogen-fn-4x256k": "Qwen3.8-Flash-Next, Halogen 0.21.0 default config 4 x 256K (ai-01; v2 checkpoint + MTP drafter r2-ht4 + n-gram table; T=0)",
    "ai01-luce-fn-4slot": "Qwen3.8-Flash-Next, Lucebox UD-Q4_K_XL + MTP, 4-slot variant at N=1 (ai-01; MTP k=7 with 1 live request, as at c=1; T=0)",
    "ai02-ds4-q2": "DeepSeek V4 Flash, ds4-server Q2 (IQ2XXS-w2Q2K) + DSpark support model, ONE box (ai-02; speed-only baseline for the two-box split; ctx 131,072, 1 session; DSpark loaded but no measurable speedup; thinking on, where ds4 ignores client sampling so T=0 is not honoured; DeepSeek tokenizer, so prompt tokens differ)",
    "ai02-qwen4-vllm": "Qwen4-35B-A3B FP8, vLLM main @98c7ff9 (gfx1151 build, AITER off, fp8 KV, prefix caching, ctx 262,144, max-num-seqs 4, no MTP) on ai-02; reasoning_effort omitted (template rejects medium); first probe run got HTTP 400 at every depth for that reason (preserved), this is the disclosed rerun",
    "ai02-fn-v021": "Qwen3.8-Flash-Next, Halogen 0.21.0 4 x 256K on ai-02 (T=0; seed mb-v023-v021, depths 32K/128K/256K)",
    "ai02-fn-v0232": "Qwen3.8-Flash-Next, Halogen 0.23.2 4 x 256K on ai-02 (T=0; same prompts as 0.21.0; disk prompt cache engine-keyed, cold; 3 greedy identity prompts byte-identical to 0.21.0, identity.json sha256 6c07bd46… on both)",
    "twobox-ds4-q4": "DeepSeek V4 Flash, ds4 pipeline Q4 over TWO boxes (coordinator ai-02 layers 0:21 + worker ai-01 layers 22:output over USB4; ctx 131,072, 1 session, no DSpark; thinking on, T not honoured)",
}
KEEP = ("n", "kind", "targetTokens", "promptChars", "promptSha256", "score", "ttftSeconds", "wallSeconds", "usage",
        "serverTimings", "finishReason", "reasoningChars", "replySha256", "prefillTokPerSec", "decodeTokPerSec",
        "healthBefore", "error", "skipped")
out = {"kind": "prefill-decode-probe", "schema_version": 1,
       "method": ("Same deterministic seeded retrieval prompts (seed mb-pfdec-1; 8 vault codes in filler, exact JSON match) "
                  "at 8K/32K/64K target tokens, concurrency 1, cold, streamed, temperature 0, thinking on (medium), "
                  "max_tokens 8,192, on an idle server. Prefill tok/s = server prompt tokens / TTFT; decode tok/s = "
                  "completion tokens (incl. reasoning) / (wall - TTFT). Synthetic speed reference for the runtime "
                  "comparison, not the task matrix. Energy unknown (not measured)."),
       "servers": {}}
for key, label in SERVERS.items():
    R = S / ({"ai02-qwen4-vllm": "mbr5-pfdec-ai02-qwen4-vllm-n1-b"}.get(key) or f"mbr5-pfdec-{key}-n1")
    attempts = []
    for p in sorted(R.glob("attempt-*.json")):
        a = json.loads(p.read_bytes())
        attempts.append({**{k: a.get(k) for k in KEEP if k in a}, "attemptSha256": hashlib.sha256(p.read_bytes()).hexdigest()})
    probe = json.loads((R / "probe.json").read_bytes())
    out["servers"][key] = {"label": label, "root": R.name, "probe": probe, "attempts": attempts}
Path(sys.argv[1]).write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
for key, s in out["servers"].items():
    for a in s["attempts"]:
        print(key, a["targetTokens"], (a.get("usage") or {}).get("prompt_tokens"), a["score"], round(a["prefillTokPerSec"]), round(a["decodeTokPerSec"]))
