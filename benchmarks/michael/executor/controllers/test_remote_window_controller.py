"""Controller-only checks for the home-strix remote window (no network)."""
import json
import os
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).parent
sys.path.insert(0, "/Users/mvh/.copilot/session-state/aedc6f27-7928-4104-92d4-6bd71919d020/files/native-dev")
sys.path.insert(0, str(HERE))
os.environ.setdefault("MB_LOCAL_TASKS", "local_tasks_v15fix.json")
import remote_window_controller as remote  # noqa: E402


def condition(probe="slots", **extra):
    return {"endpoint": "http://ai-01:8080/v1", "remoteHost": "ai-01", "quiescenceProbe": probe,
            "requestNamespace": "mbr3-home-t", "owningSession": "s", "deployment": "home-strix", "model": "m", **extra}


def test_quiescence_probes_and_ambiguity(monkeypatch):
    monkeypatch.setattr(remote, "get", lambda c, r: [{"is_processing": False}, {"is_processing": True}])
    assert remote.quiescence(condition())["activeRequests"] == 1
    monkeypatch.setattr(remote, "get", lambda c, r: [{"busy": 1}])
    with pytest.raises(remote.api.TrialError, match="ambiguous"):
        remote.quiescence(condition())
    assert remote.quiescence(condition("none"))["activeRequests"] is None


def test_server_trend_stops_on_swap_growth_and_memory():
    trend = remote.ServerTrend()
    trend.observe({"swapUsedBytes": 0, "memAvailablePercent": 50})
    trend.observe({"swapUsedBytes": 1, "memAvailablePercent": 50})
    with pytest.raises(remote.api.TrialError, match="swap"):
        trend.observe({"swapUsedBytes": 2, "memAvailablePercent": 50})
    with pytest.raises(remote.api.TrialError, match="memory"):
        remote.ServerTrend().observe({"swapUsedBytes": 0, "memAvailablePercent": 4})


def test_release_requires_closed_admissions_drained_slots_and_idle_probe(tmp_path, monkeypatch):
    (tmp_path / "condition.json").write_text(json.dumps(condition()))
    (tmp_path / "schedule.json").write_text(json.dumps([{"task": "a", "slot": "trials/a/repeat-1"}]))
    run = tmp_path / "trials/a/repeat-1/m"
    (run / "receipt").mkdir(parents=True)
    (tmp_path / "trials/a/repeat-1/ledger.jsonl").write_text("")
    (tmp_path / "execution-ended.json").write_text(json.dumps({"executed": ["a"]}))
    events = [{"type": "local_request_started", "requestId": "chatcmpl-mbr3-home-t-1"}]
    (run / "receipt/terminal.json").write_text(json.dumps({"localInference": {"events": events,
        "release": {"ownedRequestsDrained": True, "drainBasis": "observed idle via slots"}}}))
    (run / "local-outcome.json").write_text(json.dumps({"quiescent": True}))
    monkeypatch.setattr(remote, "quiescence", lambda c: {"ok": True, "activeRequests": 1})
    with pytest.raises(remote.api.TrialError, match="unproven"):
        remote.release(tmp_path)                                  # busy server: no grading
    (tmp_path / "release.json").unlink()
    monkeypatch.setattr(remote, "quiescence", lambda c: {"ok": True, "activeRequests": 0})
    receipt = remote.release(tmp_path)
    assert receipt["released"] is True and receipt["serverRestoration"].startswith("not applicable")
    (tmp_path / "release.json").unlink()
    (tmp_path / "execution-ended.json").unlink()                  # absence of closure is not proof
    with pytest.raises(remote.api.TrialError, match="unproven"):
        remote.release(tmp_path)


def test_run_parallel_runs_n_streams_and_stops_admissions_on_window_stop(tmp_path, monkeypatch):
    import threading
    cond = condition("props-load", sweepStreams=2, windowStartMs=__import__("time").time() * 1000 + 200,
                     windowEndMs=__import__("time").time() * 1000 + 3600e3)
    (tmp_path / "condition.json").write_text(json.dumps(cond))
    schedule = [{"task": t, "slot": f"trials/{t}/repeat-1"} for t in ("a", "b", "c", "d", "e")]
    (tmp_path / "schedule.json").write_text(json.dumps(schedule))
    (tmp_path / "boundaries").mkdir()
    active, peak, lock = [0], [0], threading.Lock()

    def execute(slot, stop_requested=None):
        with lock:
            active[0] += 1; peak[0] = max(peak[0], active[0])
        __import__("time").sleep(0.2)
        run = slot / "m" / "receipt"; run.mkdir(parents=True); (slot / "ledger.jsonl").write_text("")
        bad = slot.parent.name == "b"
        (run / "terminal.json").write_text(json.dumps({"stopReason": "runtime:local_http_status:500" if bad else "session_idle",
                                                        "localInference": {"events": []}}))
        with lock:
            active[0] -= 1
        return {"quiescent": True, "backendDrained": True, "status": "x"}

    monkeypatch.setattr(remote.local_trial, "execute", execute)
    monkeypatch.setattr(remote, "boundary", lambda *a: None)
    monkeypatch.setattr(remote, "level_sampler", lambda c, out: type("P", (), {"terminate": lambda self: None})())
    monkeypatch.setattr(remote, "level_energy", lambda *a: {"energyJoules": None})
    monkeypatch.setattr(remote, "release", lambda root: (root / "release.json").write_text("{}"))
    monkeypatch.setattr(remote.subprocess, "Popen", lambda *a, **k: type("P", (), {"terminate": lambda self: None})())
    remote.run_parallel(tmp_path, 2)
    executed = json.loads((tmp_path / "execution-ended.json").read_text())["executed"]
    assert peak[0] == 2                                   # two streams overlapped
    assert "b" in executed and len(executed) < 5          # window-level stop ended new admissions


def test_budget_abort_continues_only_after_verified_idle(tmp_path, monkeypatch):
    cond = condition("props-load", windowEndMs=__import__("time").time() * 1000 + 3600e3, continueAfterBudgetAbort=True)
    schedule = [{"task": t, "slot": f"trials/{t}/repeat-1"} for t in ("a", "b", "c")]
    def execute(slot):
        run = slot / "m" / "receipt"; run.mkdir(parents=True)
        timeout = slot.parent.name == "a"
        (run / "terminal.json").write_text(json.dumps({"stopReason": "timeout" if timeout else "session_idle",
            "partialBudgetExhausted": timeout, "localInference": {"events": [
                {"type": "local_request_failed", "aborted": True, "httpStatus": None}] if timeout else []}}))
        return {"quiescent": True, "backendDrained": True, "status": "x"}
    idle = iter([{"activeRequests": 1}, {"activeRequests": 0}])
    monkeypatch.setattr(remote, "quiescence", lambda c: next(idle))
    monkeypatch.setattr(remote.time, "sleep", lambda s: None)
    executed = remote.admit_tasks_continuing(tmp_path, cond, schedule, [], lambda label: None, execute)
    assert executed == ["a", "b", "c"] and (tmp_path / "idle-after-budget-a.json").exists()
    # Without the disclosed flag, or with a non-abort failure, the window still stops.
    for flag, failed in ((False, {"aborted": True, "httpStatus": None}), (True, {"aborted": False, "httpStatus": 500})):
        root = tmp_path / f"r{flag}{failed['httpStatus']}"; root.mkdir()
        def execute2(slot, failed=failed):
            run = slot / "m" / "receipt"; run.mkdir(parents=True)
            (run / "terminal.json").write_text(json.dumps({"stopReason": "timeout", "partialBudgetExhausted": True,
                "localInference": {"events": [{"type": "local_request_failed", **failed}]}}))
            return {"quiescent": True, "backendDrained": True, "status": "x"}
        monkeypatch.setattr(remote, "quiescence", lambda c: {"activeRequests": 0})
        out = remote.admit_tasks_continuing(root, {**cond, "continueAfterBudgetAbort": flag}, schedule, [], lambda l: None, execute2)
        assert out == ["a"]
