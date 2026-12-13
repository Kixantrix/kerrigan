"""Attribute v15 local non-passes with cloud judges (native sandbox, no Docker); stop launching at a cutoff."""
import json, os, sys, time
from pathlib import Path
sys.path.insert(0, "/Users/mvh/.copilot/repos/copilot-worktrees/kerrigan/kixantrix-verbose-enigma")
from benchmarks.michael.curriculum import live, admit
if os.environ.get("MB_ATTR_JUDGES") == "sonnet-gemini":
    admit.AUDITORS = (("claude-sonnet-5.5", "anthropic"), ("gemini-4-neon", "google"))
elif os.environ.get("MB_ATTR_JUDGES") == "gemini-gpt-diagnostic":  # diagnosis only (Sonnet judge outage); not a sealed panel
    admit.AUDITORS = (("gemini-4-neon", "google"), ("gpt-5.6-sol", "openai"))
OWNED = Path("/Users/mvh/.copilot/session-state/a45ee9a4-394e-4af7-afba-d8f78ae19672/files/local-mxc")
M = sys.argv[3] if len(sys.argv) > 3 else "mtplx-inkling-2-mini-optimized-quality"
root = OWNED / sys.argv[1]
safety = {**json.loads((OWNED / os.environ.get("MB_ATTR_SAFETY", "mbr3-v13-safety") / "safety.json").read_bytes()), "condition": "MB-R3"}
cutoff = float(sys.argv[2])
for o in json.loads((root / "finalized.json").read_bytes())["outcomes"]:
    if o["status"] != "fail":
        continue
    where = root / "attribution" / o["task"] / "repeat-1" / M
    if not (where / "attribution.json").exists():
        if time.time() > cutoff:
            print("deferred", o["task"], flush=True); continue
        try:
            live.attribution(OWNED, where, o["task"], root / "trials" / o["task"] / "repeat-1" / M, safety)
        except Exception as error:
            print("attribution-error", o["task"], error, flush=True); continue
    a = json.loads((where / "attribution.json").read_bytes())
    print(o["task"], a["cause"], [(v["cause"], v.get("confidence")) for v in a["verdicts"]], flush=True)
