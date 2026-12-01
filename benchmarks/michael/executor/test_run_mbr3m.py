"""Controller-only: one poisoned batch must not stop the rest of a cohort."""
import importlib.util
import io
import json
from pathlib import Path

spec = importlib.util.spec_from_file_location("run_mbr3m", Path(__file__).parent / "run_mbr3m.py")
run_mbr3m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run_mbr3m)


def test_missing_predecessor_is_a_slot_error_and_the_cohort_continues(tmp_path, monkeypatch):
    calls = []

    def execute(owned, batch, name, model, order, proof, policy, **kw):
        calls.append((name, model))
        if (name, model) == ("poisoned", "a"):
            raise run_mbr3m.api.TrialError("current-source native safety required")
        if (name, model) == ("crashy", "a"):
            raise FileNotFoundError("deferred-outcome.json")
        (batch / model).mkdir(parents=True)
        (batch / model / "deferred-outcome.json").write_text(json.dumps({"quiescent": True}))
        return {"status": "awaiting-deferred-verification", "elapsedSeconds": 1.0}

    monkeypatch.setattr(run_mbr3m.native, "execute", execute)
    monkeypatch.setattr(run_mbr3m, "policy", lambda name: {"activeSeconds": 1})
    schedule = [{"task": t, "repeat": 1, "models": ["a", "b"]} for t in ("poisoned", "crashy", "healthy")]
    log = io.StringIO()
    run_mbr3m.run_schedule(tmp_path, schedule, {}, log)
    lines = log.getvalue().splitlines()
    assert calls == [("poisoned", "a"), ("crashy", "a"), ("healthy", "a"), ("healthy", "b")]
    assert "slot-error poisoned 1 b previous model outcome missing" in lines
    assert any(l.startswith("slot-error crashy 1 a FileNotFoundError") for l in lines)
    assert lines[-1] == "phase-complete " + tmp_path.name
