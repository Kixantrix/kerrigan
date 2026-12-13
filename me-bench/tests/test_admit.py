"""AC-ME-003 (audit_flags_seeded_defects) plus receipts, caching, Harbor check/lint consumption and successors.
Model auditors are scripted fakes; the mechanical gate uses a scripted executor (mining tests cover real runs)."""

import json

import pytest
from conftest import TEST_CMD

from mebench import admit, audit, executors, harbor_checks, harbor_task, mine, receipts

PATCH = """--- a/calc.py
+++ b/calc.py
@@ -1 +1,2 @@
-def area(w, h): pass
+def area(w, h):
+    return max(0, w) * max(0, h)  # negative sides clamp to zero
"""


def make_task(store, name, instruction, *, version=1, predecessor=None, test="assert area(2, 3) == 6\n"):
    task = store / name
    (task / "environment").mkdir(parents=True)
    (task / "environment" / "Dockerfile").write_text("FROM python:3.12-slim\nWORKDIR /app\n")
    (task / "solution").mkdir()
    (task / "solution" / "solution.patch").write_text(PATCH)
    harbor_task.write_executable(task / "solution" / "solve.sh", harbor_task.SOLVE_SH)
    (task / "tests" / "files").mkdir(parents=True)
    (task / "tests" / "files" / "test_area.py").write_text("from calc import area\n\n\ndef test_area():\n    " + test)
    harbor_task.write_executable(task / "tests" / "test.sh", harbor_task.test_script("pytest {tests}", []))
    (task / "instruction.md").write_text(instruction)
    meta = {"work_type": "implement", "split": "dev", "version": version, "source": "authored",
            "provenance": {"source_repo": "acme/geo"}}
    if predecessor:
        meta["predecessor"] = predecessor
    (task / "task.toml").write_text(harbor_task.dumps_toml(
        {"schema_version": "1.4", "task": {"name": f"acme/{name}"}, "metadata": {"mebench": meta}}))
    return task


class ScriptedExecutor:
    name = "scripted"

    def __init__(self, base=0.0, oracle=(1.0, 1.0), error=None):
        self.base, self.oracle, self.error, self.calls = base, list(oracle), error, 0

    def run(self, task_dir, agent):
        self.calls += 1
        if self.error:
            return executors.Trial(agent, None, 0.0, self.error)
        if agent == "nop":
            return executors.Trial(agent, self.base, 0.1)
        return executors.Trial(agent, self.oracle.pop(0) if len(self.oracle) > 1 else self.oracle[0], 0.1)


class ScriptedAuditor:
    """Flags findings when a marker appears in the instruction it is shown."""

    def __init__(self, rules=None, raw=None, expect="test_area"):
        self.model, self.rules, self.raw, self.expect, self.calls = "fake-model", rules or {}, raw, expect, 0

    def complete(self, messages):
        self.calls += 1
        if self.raw is not None:
            return self.raw
        assert messages[0]["content"] == audit.AUDIT_PROMPT
        payload = json.loads(messages[1]["content"])
        assert self.expect in json.dumps(payload["tests"]) and payload["solution"]
        findings = [{"kind": kind, "citation": marker, "detail": "seeded"}
                    for marker, kind in self.rules.items() if marker in payload["instruction"]]
        return "```json\n" + json.dumps({"findings": findings, "admit": not findings}) + "\n```"


SEEDED = {"CONTRADICT": "contradiction", "UNTESTED": "untested_requirement", "OVERSPEC": "overspecified_test"}


def config(executor=None, *auditors, **kwargs):
    auditors = auditors or (ScriptedAuditor(SEEDED), ScriptedAuditor(SEEDED))
    return admit.AdmitConfig(executor=executor or ScriptedExecutor(),
                             auditors=[admit.Auditor(f"a{i}", fam, a) for i, (a, fam) in
                                       enumerate(zip(auditors, ["anthropic", "openai", "qwen"]))], **kwargs)


@pytest.fixture
def store(tmp_path):
    s = tmp_path / "store"
    s.mkdir()
    return s


def test_audit_flags_seeded_defects(store):
    cases = {
        "clean": ("Write `area(w, h)` returning the rectangle area.", "admitted", []),
        "contradiction": ("CONTRADICT: area must return the perimeter.", "rejected", ["contradiction"]),
        "leaked": ("Implement area. Hint: return max(0, w) * max(0, h)  # negative sides clamp to zero",
                   "rejected", ["deterministic:leakage"]),
        "overspecified": ("OVERSPEC: write area.", "admitted_with_findings", ["overspecified_test"]),
        "untested": ("UNTESTED: write area and log every call.", "admitted_with_findings", ["untested_requirement"]),
    }
    for name, (text, state, reasons) in cases.items():
        receipt = admit.admit_task(make_task(store, name, text), config())
        assert (receipt["decision"]["state"], receipt["decision"]["reasons"]) == (state, reasons), name
        assert receipts.verify(receipt) and receipts.current(store / name) == receipt
    findings = receipts.read(store / "contradiction")["audits"][0]["findings"]
    assert findings[0]["citation"] == "CONTRADICT"


def test_deterministic_leakage_wins_without_calling_models(store):
    auditor = ScriptedAuditor()
    task = make_task(store, "leaked", "Use: return max(0, w) * max(0, h)  # negative sides clamp to zero")
    receipt = admit.admit_task(task, config(None, auditor, ScriptedAuditor()))
    assert receipt["decision"]["state"] == "rejected" and auditor.calls == 0
    assert receipt["deterministic"][0]["kind"] == "leakage"


def test_hidden_tests_visible_in_image_is_leakage(store):
    task = make_task(store, "copied", "Write area.")
    (task / "environment" / "Dockerfile").write_text("FROM python:3.12-slim\nCOPY tests /app/tests\n")
    assert admit.admit_task(task, config())["decision"]["reasons"] == ["deterministic:leakage"]


@pytest.mark.parametrize("executor,state,reasons", [
    (ScriptedExecutor(base=1.0), "rejected", ["base_passes"]),
    (ScriptedExecutor(oracle=(0.0, 0.0)), "rejected", ["oracle_fails"]),
    (ScriptedExecutor(oracle=(1.0, 0.0)), "rejected", ["flaky"]),
    (ScriptedExecutor(error="docker daemon not running"), "error", ["nop: docker daemon not running"]),
])
def test_mechanical_gate_decides_first(store, executor, state, reasons):
    auditor = ScriptedAuditor()
    receipt = admit.admit_task(make_task(store, "t", "Write area."), config(executor, auditor, ScriptedAuditor()))
    assert (receipt["decision"]["state"], receipt["decision"]["reasons"]) == (state, reasons)
    assert auditor.calls == 0


def test_needs_two_families_and_broken_auditors_count_as_missing(store):
    receipt = admit.admit_task(make_task(store, "one", "Write area."), config(None, ScriptedAuditor()))
    assert receipt["decision"] == {"state": "provisional", "reasons": ["need audits from 2 model families, have 1"]}
    receipt = admit.admit_task(make_task(store, "broken", "Write area."),
                               config(None, ScriptedAuditor(), ScriptedAuditor(raw="I think it's fine")))
    assert receipt["decision"]["state"] == "provisional"
    assert "VerdictError" in receipt["audits"][1]["error"]
    bad_kind = json.dumps({"findings": [{"kind": "vibes", "citation": "x"}], "admit": False})
    receipt = admit.admit_task(make_task(store, "badkind", "Write area."),
                               config(None, ScriptedAuditor(), ScriptedAuditor(raw=bad_kind)))
    assert "known kind" in receipt["audits"][1]["error"]


def test_harbor_check_report_counts_as_an_audit(store):
    report = {"results": [{"task_name": "acme/t", "cost_usd": 0.12, "checks": {
        "behavior_in_task_description": {"outcome": "fail", "explanation": "tests require clamping"},
        "typos": {"outcome": "fail", "explanation": "'recieve'"},
        "behavior_in_tests": {"outcome": "pass", "explanation": ""},
        "pinned_dependencies": {"outcome": "not_applicable", "explanation": ""}}}]}
    cfg = config(None, ScriptedAuditor(), check=lambda d: report, check_family="anthropic",
                 check_model="claude-sonnet-5.5")
    cfg.auditors = cfg.auditors[:1]  # one model auditor + harbor check, same family -> still provisional
    receipt = admit.admit_task(make_task(store, "t", "Write area."), cfg)
    assert receipt["decision"]["state"] == "provisional"
    check = receipt["harbor_check"]
    assert [f["kind"] for f in check["findings"]] == ["overspecified_test"]
    assert [h["citation"] for h in check["hygiene"]] == ["harbor check: typos"]
    cfg.check_family, cfg.force = "openai", True
    receipt = admit.admit_task(store / "t", cfg)
    assert receipt["decision"] == {"state": "admitted_with_findings", "reasons": ["overspecified_test"]}


@pytest.mark.parametrize("check,kind", [("anti_cheating_measures", "leakage"),
                                        ("behavior_in_tests", "untested_requirement")])
def test_harbor_check_mapping(check, kind):
    entry = harbor_checks.audit_from_check(
        {"results": [{"checks": {check: {"outcome": "fail", "explanation": "x"}}}]}, family="f", model=None)
    assert entry["findings"][0]["kind"] == kind


def test_harbor_check_error_is_missing_evidence():
    entry = harbor_checks.audit_from_check({"results": [{"error": "agent crashed"}]}, family="f", model="m")
    assert entry == {"source": "harbor-check:m", "family": "f", "error": "agent crashed"}


def test_harbor_lint_leak_is_deterministic_and_shared_verifier_is_expected(store):
    lint = [{"rule": "agent-image-test-leak", "path": "environment/Dockerfile", "message": "tests in image"},
            {"rule": "shared-verifier", "path": "task.toml", "message": "shared"},
            {"rule": "unpinned-image", "path": "environment/Dockerfile", "message": "pin it"}]
    auditor = ScriptedAuditor()
    receipt = admit.admit_task(make_task(store, "t", "Write area."),
                               config(None, auditor, ScriptedAuditor(), lint=lambda d: lint))
    assert receipt["decision"] == {"state": "rejected", "reasons": ["deterministic:leakage"]}
    assert [h["citation"] for h in receipt["harbor_lint"]["hygiene"]] == [
        "harbor lint: unpinned-image environment/Dockerfile"]
    assert auditor.calls == 0


def test_receipts_are_cached_by_content_and_invalidated_by_edits(store):
    executor, a, b = ScriptedExecutor(), ScriptedAuditor(), ScriptedAuditor()
    task = make_task(store, "t", "Write area.")
    first = admit.admit_task(task, config(executor, a, b))
    assert admit.admit_task(task, config(executor, a, b)) == first
    assert (executor.calls, a.calls) == (3, 1)
    (task / "instruction.md").write_text("Write area(w, h).")
    second = admit.admit_task(task, config(executor, a, b))
    assert second["task_sha256"] != first["task_sha256"] and a.calls == 2
    assert executor.calls == 6  # mechanical rerun after a content change


def test_tampered_receipt_is_not_trusted(store):
    task = make_task(store, "t", "Write area.")
    admit.admit_task(task, config())
    data = receipts.read(task)
    data["decision"]["state"] = "admitted_with_findings"
    receipts.write(task, data)
    assert receipts.current(task) is None


def test_successor_retires_predecessor_with_evidence(store):
    old = make_task(store, "area-v1", "CONTRADICT: area returns the perimeter.")
    new = make_task(store, "area-v2", "Write `area(w, h)` returning the area.", version=2,
                    predecessor="acme/area-v1")
    cfg = config()
    assert admit.admit_task(old, cfg)["decision"]["state"] == "rejected"
    successor = admit.admit_task(new, cfg)
    assert successor["decision"]["state"] == "admitted"
    assert successor["predecessor"] == {"name": "acme/area-v1", "status": "retired"}
    retired = receipts.current(old)
    assert retired["decision"]["state"] == "retired"
    evidence = retired["decision"]["evidence"]
    assert evidence["successor_receipt_sha256"] == receipts.read(new)["receipt_sha256"]
    assert evidence["predecessor_reasons"] == ["contradiction"]
    assert admit.admit_task(old, cfg)["decision"]["state"] == "retired"  # stays retired


def test_rejected_successor_does_not_retire_and_missing_predecessor_is_disclosed(store):
    old = make_task(store, "v1", "Write area.")
    admit.admit_task(old, config())
    admit.admit_task(make_task(store, "v2", "CONTRADICT", version=2, predecessor="v1"), config())
    assert receipts.current(old)["decision"]["state"] == "admitted"
    lone = admit.admit_task(make_task(store, "v3", "Write area.", version=3, predecessor="acme/gone"), config())
    assert lone["predecessor"] == {"name": "acme/gone", "status": "not_found"}


def test_blind_results_are_adjudicated(store):
    task = make_task(store, "t", "Write area.")
    cfg = config()
    assert admit.admit_task(task, cfg, blind_results=[{"passed": False, "adjudication": None}])["decision"] == {
        "state": "provisional", "reasons": ["blind failure awaiting adjudication"]}
    verdict = audit.validate_verdict("adjudication", {"cause": "task", "citation": "instruction line 1"})
    assert admit.admit_task(task, cfg, blind_results=[{"passed": False, "adjudication": verdict}])["decision"][
        "state"] == "rejected"
    cfg.require_blind, cfg.force = True, True
    assert admit.admit_task(task, cfg)["decision"]["reasons"] == ["blind solve required but not run"]


def test_mined_tasks_flow_into_admission(fixture_repo, tmp_path):
    cfg = mine.MineConfig(repo=fixture_repo, out=tmp_path / "tasks", repo_name="acme/calc", test_cmd=TEST_CMD,
                          held_out=0.0)
    mine.mine(cfg, executors.HostExecutor())
    executor = ScriptedExecutor()
    auditors = (ScriptedAuditor(expect="tests/files/tests/test_"), ScriptedAuditor(expect="tests/test.sh"))
    states = {d.name: admit.admit_task(d, config(executor, *auditors))["decision"]["state"]
              for d in admit.task_dirs([cfg.out])}
    assert states == {"calc-pr1": "admitted", "calc-pr6": "admitted"}
    assert executor.calls == 0  # mechanical evidence reused from the miner's receipts
