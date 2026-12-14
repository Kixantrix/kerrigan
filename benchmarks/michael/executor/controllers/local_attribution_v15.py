"""Attribute v15 local non-passes with cloud judges (native sandbox, no Docker); stop launching at a cutoff."""
import json, os, sys, time
from pathlib import Path
sys.path.insert(0, "/Users/mvh/.copilot/repos/copilot-worktrees/kerrigan/kixantrix-verbose-enigma")
from benchmarks.michael.curriculum import live, admit
if os.environ.get("MB_ATTR_JUDGES") == "sonnet-gemini":
    admit.AUDITORS = (("claude-sonnet-5.5", "anthropic"), ("gemini-4-neon", "google"))
elif os.environ.get("MB_ATTR_JUDGES") == "gpt-gemini":
    # Coordinator-approved substitution (2026-12-13): claude-sonnet-5.5 sustained HTTP 429 through the full backoff;
    # gpt-6.2-sol takes the Anthropic seat, gemini-4-neon kept (two families). Disclosed per receipt (judge-panel.json).
    admit.AUDITORS = (("gpt-6.2-sol", "openai"), ("gemini-4-neon", "google"))
elif os.environ.get("MB_ATTR_JUDGES") == "gemini-gpt-diagnostic":  # diagnosis only (Sonnet judge outage); not a sealed panel
    admit.AUDITORS = (("gemini-4-neon", "google"), ("gpt-5.6-sol", "openai"))
OWNED = Path("/Users/mvh/.copilot/session-state/a45ee9a4-394e-4af7-afba-d8f78ae19672/files/local-mxc")
M = sys.argv[3] if len(sys.argv) > 3 else "mtplx-inkling-2-mini-optimized-quality"
root = OWNED / sys.argv[1]
safety = {**json.loads((OWNED / os.environ.get("MB_ATTR_SAFETY", "mbr3-v13-safety") / "safety.json").read_bytes()), "condition": "MB-R3"}
cutoff = float(sys.argv[2])


# Judge queries are not benchmark trials: an HTTP 429 (account request-rate limit; the frozen trial guard stops a
# session at the first model.call_failure) is retried after a backoff. The failed judge directory is preserved.
_query = live.query
BACKOFF = [int(x) for x in os.environ.get("MB_ATTR_429_BACKOFF", "120,300,600,900").split(",")]


def _rate_limited(run):
    try:
        t = json.loads((Path(run) / "receipt/terminal.json").read_bytes())
    except (OSError, ValueError):
        return False
    return any(r["message"].get("params", {}).get("event", {}).get("type") == "model.call_failure" and
               r["message"]["params"]["event"].get("data", {}).get("statusCode") == 429 for r in t["messages"])


class Deferred(Exception):
    pass


# User rule (2026-12-13, "space it out"): one judge query at a time, >= 30 s between queries, 429 backoff, and if
# 429s persist through the backoff, defer the rest of the panel to the next watchdog cycle.
SPACING = float(os.environ.get("MB_ATTR_SPACING_SECONDS", "30"))
_last = [0.0]


def query_with_backoff(owned, qroot, name, req, safety):
    qroot = Path(qroot)
    for attempt, wait in enumerate([*BACKOFF, None]):
        gap = SPACING - (time.monotonic() - _last[0])
        if gap > 0:
            time.sleep(gap)
        try:
            return _query(owned, qroot, name, req, safety)
        except Exception:
            if not _rate_limited(qroot / req["model"]):
                raise
            if wait is None:
                kept = qroot.with_name(f"{qroot.name}.http429-attempt{attempt + 1}-{int(time.time())}")
                qroot.rename(kept)
                raise Deferred(f"429 persisted through backoff; preserved {kept.name}")
            kept = qroot.with_name(f"{qroot.name}.http429-attempt{attempt + 1}-{int(time.time())}")
            qroot.rename(kept)
            print("judge-429", name, req["model"], "preserved", kept.name, "retry in", wait, "s", flush=True)
            time.sleep(wait)
        finally:
            _last[0] = time.monotonic()


live.query = query_with_backoff
for o in json.loads((root / "finalized.json").read_bytes())["outcomes"]:
    if o["status"] != "fail":
        continue
    where = root / "attribution" / o["task"] / "repeat-1" / M
    if not (where / "attribution.json").exists():
        if time.time() > cutoff:
            print("deferred", o["task"], flush=True); continue
        try:
            live.attribution(OWNED, where, o["task"], root / "trials" / o["task"] / "repeat-1" / M, safety)
        except Deferred as error:
            print("deferred-429", o["task"], error, "- remaining panels deferred to the next watchdog cycle", flush=True)
            break
        except Exception as error:
            print("attribution-error", o["task"], error, flush=True); continue
    if os.environ.get("MB_ATTR_JUDGES") == "gpt-gemini" and not (where / "judge-panel.json").exists():
        (where / "judge-panel.json").write_text(json.dumps({"panel": [list(x) for x in admit.AUDITORS],
            "frozenPanel": [["claude-sonnet-5.5", "anthropic"], ["gemini-4-neon", "google"]],
            "substitution": "gpt-6.2-sol replaces claude-sonnet-5.5 (sustained HTTP 429 through the 120/300/600/900 s "
                            "backoff in two consecutive cycles); coordinator-approved 2026-12-13; cross-family kept",
            "preservedFailedAttempts": sorted(p.name for p in where.glob("judge-*.http429-*"))}, indent=1) + "\n")
    a = json.loads((where / "attribution.json").read_bytes())
    print(o["task"], a["cause"], [(v["cause"], v.get("confidence")) for v in a["verdicts"]], flush=True)
