"""N concurrent long-context retrieval sessions (distinct seeds) started together; per-session TTFT/prefill/decode."""
import json, sys, threading, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import context_depth_probe as p
root, endpoint, model, n, depth = Path(sys.argv[1]), sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
root.mkdir(parents=True, exist_ok=False)
prompts = [p.retrieval_prompt(depth, f"mb-conc-long-{i}") for i in range(n)]
res = [None] * n
bar = threading.Barrier(n)
def go(i):
    bar.wait(); t0 = time.time()
    try:
        r = p.stream_request(endpoint, model, prompts[i][0], 3000, f"mb-conc-long-{i}")
        u = r["usage"] or {}; pt, ct, t = u.get("prompt_tokens"), u.get("completion_tokens"), r["ttftSeconds"]
        res[i] = {"session": i, "promptTokens": pt, "score": p.score_retrieval(r["reply"], prompts[i][1]), "ttftSeconds": t,
                  "wallSeconds": r["wallSeconds"], "prefillTokPerSec": pt / t if pt and t else None,
                  "decodeTokPerSec": ct / (r["wallSeconds"] - t) if ct and t and r["wallSeconds"] > t else None, "startEpoch": t0}
    except Exception as e:
        res[i] = {"session": i, "error": f"{type(e).__name__}: {str(e)[:200]}"}
ts = [threading.Thread(target=go, args=(i,)) for i in range(n)]
[t.start() for t in ts]; [t.join() for t in ts]
(root / "sessions.json").write_text(json.dumps({"n": n, "targetTokens": depth, "sessions": res}, indent=1))
for r in res: print(json.dumps(r))
