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
