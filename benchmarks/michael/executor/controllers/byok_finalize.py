"""Grade a deferred BYOK cohort after release (Mac inference windows: no VM during inference).
usage: byok_finalize.py ROOT_ALIAS MODEL RELEASED_AT_MS"""
import json, os, sys
from pathlib import Path
REPO = Path(os.environ.get("MB_BYOK_REPO", "/Users/mvh/.copilot/session-state/aedc6f27-7928-4104-92d4-6bd71919d020/files/native-v30"))
OWNED = Path(os.environ.get("MB_OWNED", "/Users/mvh/.copilot/session-state/a45ee9a4-394e-4af7-afba-d8f78ae19672/files/local-mxc"))
sys.path.insert(0, str(REPO))
from benchmarks.michael.replay_trial import curriculum as native  # noqa: E402
alias, model, raw = sys.argv[1], sys.argv[2], sys.argv[3].strip()
# macOS date(1) has no %3N: "date +%s%3N" yields "<seconds>3N"; read that as seconds -> ms.
released = (int(raw[:-2]) + 1) * 1000 if raw.endswith("3N") else int(raw)  # round up: the release followed collection
for batch in sorted((OWNED / alias).glob("*/repeat-1")):
    run = batch / model
    if not (run / "deferred-outcome.json").exists() or (run / "outcome.json").exists():
        continue
    try:
        o = native.finalize_deferred(batch, batch.parent.name, model, released_at_ms=released)
        print("graded", batch.parent.name, o["status"], o.get("completionSeconds"), o.get("counts"), flush=True)
    except Exception as error:
        print("grading-error", batch.parent.name, f"{type(error).__name__}: {error}", flush=True)
