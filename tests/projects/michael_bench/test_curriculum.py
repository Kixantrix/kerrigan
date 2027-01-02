"""MB-008 curriculum: catalog coverage, package exports, Docker calibration, contracts.

Integration/cloud-linux (Docker). Candidate bytes are only ever graded inside the
independent no-network Docker grader; no test imports candidate code on the host.
"""

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import pytest

from benchmarks.michael.contracts.manifests import ManifestError, manifest_reference, validate_bundle
from benchmarks.michael.ledger_report.api import Ledger, compare
from benchmarks.michael.replay_grader import api, calibrate, specs
from benchmarks.michael.tasks import curriculum, packages

ROOT = Path(__file__).resolve().parents[3]
CATALOG = json.loads((ROOT / "benchmarks/michael/curriculum/catalog.json").read_text())
CANDIDATES = CATALOG["candidates"]
SHA = re.compile(r"[0-9a-f]{40}")
EVIDENCE = {"held_out_tests", "required_facts_checklist", "metric_within_tolerance",
            "service_health_probe", "defect_coverage", "constraint_validator", "integrated_outcome"}
REQUIRED_CALIBRATED = {"Experiment", "Review and repair", "Understand and plan", "Operate"}
VALIDATOR_POLICY = json.loads((ROOT / "benchmarks/michael/local_transport/validator-task-policy.json").read_text())


# --- AC-MB-008a: catalog schema and coverage -------------------------------------------

def test_catalog_candidate_schema():
    ids = [item["id"] for item in CANDIDATES]
    assert len(ids) == len(set(ids))
    for item in CANDIDATES:
        assert item["family"] in curriculum.FAMILIES, item["id"]
        assert item["privacy"] in curriculum.PRIVACY, item["id"]
        assert item["outcome_evidence"] in EVIDENCE, item["id"]
        assert SHA.fullmatch(item["base_ref"]) and SHA.fullmatch(item["reference_ref"]), item["id"]
        assert item["base_ref"] != item["reference_ref"]
        assert re.fullmatch(r"Kixantrix/[\w.-]+", item["repo"])
        assert item["history_status"] in {"merged", "unmerged-branch"}
        assert type(item["estimated_agent_minutes"]) is int and item["estimated_agent_minutes"] > 0
        assert item["long_horizon"] == (item["estimated_agent_minutes"] > 30)
        assert item["required_environment"] and item["toolchain"] and item["grader_image"]
        if not item["grader_container_ok"]:
            assert item["grader_image"].startswith("not-containerizable: requires ")
        if item["visibility"] == "private":
            assert item["privacy"] != "public", item["id"]


def test_catalog_covers_families_mix_and_breadth():
    by_family = {family: [c for c in CANDIDATES if c["family"] == family] for family in curriculum.FAMILIES}
    assert all(len(items) >= 2 for items in by_family.values()), {k: len(v) for k, v in by_family.items()}
    # The observed mix is dominated by Gridiron research and self-hosting: not token entries.
    assert len(by_family["Experiment"]) >= 5 and len(by_family["Operate"]) >= 5
    assert sum(c["long_horizon"] for c in CANDIDATES) >= 2
    repos = {c["repo"] for c in CANDIDATES}
    for name in ("personal-selfhost", "kerrigan", "alethiometer", "taste-engine", "your-voice",
                 "vhs-video-stack", "event-media-vault", "kirkland-prototype", "clinical-scribe",
                 "voxel-solar-wallpaper", "sunday-league", "foal-rescue-meadow"):
        assert f"Kixantrix/{name}" in repos, name
    stacks = {s for c in CANDIDATES for s in c["stack"]}
    assert {"python", "typescript", "kotlin", "gdscript", "html", "canvas", "cadquery"} <= stacks


def test_user_excluded_repositories_absent():
    text = json.dumps(CANDIDATES).lower()
    assert "hobl" not in text and "windowsdeveloperconfig" not in text
    assert set(CATALOG["excluded_repositories"]) == {"Kixantrix/HOBL", "Kixantrix/WindowsDeveloperConfig"}


def test_catalog_packages_match_their_sources():
    packaged = {c["package"]: c for c in CANDIDATES if c["package"]}
    retired = {name: c for c in CANDIDATES for name in c.get("retired_packages", [])}
    pending = {name for c in CANDIDATES for name in c.get("pending_reaudit_packages", [])}
    assert set(packaged) | set(retired) | pending == {*packages.CASES, *curriculum.PACKAGES}
    assert not pending & set(curriculum.retired())
    assert set(retired) == set(curriculum.retired()) and not set(packaged) & set(retired)
    for name, item in retired.items():
        assert curriculum.retired()[name]["superseded_by"] == item["package"]
    for name, item in packaged.items():
        if name in packages.CASES:
            case = packages.CASES[name]
            assert (item["base_ref"], item["reference_ref"]) == (case["base"], case["reference"])
            assert item["family"] == "Implement"
        else:
            source = curriculum.meta(name)["source"]
            assert (item["repo"], item["base_ref"], item["reference_ref"]) == (
                source["repo"], source["base_ref"], source["reference_ref"])
            assert item["family"] == curriculum.meta(name)["family"]
            assert item["history_status"] == source["history_status"]
    families = {curriculum.meta(name)["family"] for name in curriculum.PACKAGES}
    assert REQUIRED_CALIBRATED <= families
    assert sum(c["family"] == "Implement" and bool(c["package"]) for c in CANDIDATES) >= 3


# --- AC-MB-008b/d: exact export, leakage and contracts -----------------------------------

def test_package_trees_ignore_bytecode_and_untracked_noise(tmp_path):
    name = "sr-temporal-assay"
    before = curriculum.agent_files(name)
    cache = curriculum.HERE / name / "agent" / "assay" / "__pycache__"
    cache.mkdir(exist_ok=True)
    try:
        (cache / "temporal_mech.cpython-312.pyc").write_bytes(b"bytecode")
        (curriculum.HERE / name / "agent" / "assay" / "stray.pyc").write_bytes(b"bytecode")
        assert curriculum.agent_files(name) == before
        assert curriculum.descriptor(name) == json.loads((curriculum.HERE / name / "manifest.json").read_text())
    finally:
        shutil.rmtree(cache)
        (curriculum.HERE / name / "agent" / "assay" / "stray.pyc").unlink()


@pytest.mark.parametrize("name", curriculum.PACKAGES)
def test_frozen_export_without_leakage(name, tmp_path):
    info = curriculum.meta(name)
    assert curriculum.descriptor(name) == json.loads((curriculum.HERE / name / "manifest.json").read_text())
    digest = curriculum.stage(name, tmp_path / "agent")
    assert curriculum.check_export(name, tmp_path / "agent") == digest
    exported = {p.relative_to(tmp_path / "agent").as_posix() for p in (tmp_path / "agent").rglob("*") if p.is_file()}
    assert exported == set(curriculum.agent_files(name))
    assert "TASK.md" in exported and info["grader"]["candidate"] in exported
    assert not any(part in {".git", "hidden"} for path in exported for part in Path(path).parts)
    blob = b"".join(curriculum.agent_files(name).values())
    assert curriculum.verifier_files(name)["reference"] not in blob
    assert info["source"]["base_ref"].encode() not in blob and info["source"]["reference_ref"].encode() not in blob
    assert info["residual_rubric"], "residual judgment must be recorded, not model-judged"


@pytest.mark.parametrize("contamination", [".git/config", "hidden/rows.json", "solution.patch"])
def test_export_rejects_contamination(contamination, tmp_path):
    name = curriculum.PACKAGES[0]
    curriculum.stage(name, tmp_path / "agent")
    extra = tmp_path / "agent" / contamination
    extra.parent.mkdir(parents=True, exist_ok=True)
    extra.write_text("contamination")
    with pytest.raises(ValueError, match="allowlist"):
        curriculum.check_export(name, tmp_path / "agent")


@pytest.mark.parametrize("name", curriculum.PACKAGES)
def test_export_rejects_reference_substitution_and_symlink(name, tmp_path):
    curriculum.stage(name, tmp_path / "agent")
    candidate = tmp_path / "agent" / curriculum.meta(name)["grader"]["candidate"]
    candidate.write_bytes(curriculum.verifier_files(name)["reference"])
    with pytest.raises(ValueError, match="allowlist"):
        curriculum.check_export(name, tmp_path / "agent")
    candidate.unlink()
    candidate.symlink_to(curriculum.HERE / name / "hidden" / "reference")
    with pytest.raises(ValueError, match="symlink"):
        curriculum.check_export(name, tmp_path / "agent")


def test_hidden_expected_values_cannot_leak_into_export(tmp_path, monkeypatch):
    name = "plan-dashboard-waves"
    original = curriculum.agent_files

    def leaky(task):
        files = original(task)
        files["TASK.md"] += b"\nHint: implicit shared manifest conflict between M2.2 and M2.3 identified\n"
        return files

    curriculum.stage(name, tmp_path / "agent")
    monkeypatch.setattr(curriculum, "agent_files", leaky)
    (tmp_path / "agent/TASK.md").write_bytes(leaky(name)["TASK.md"])
    with pytest.raises(ValueError, match="leaks"):
        curriculum.check_export(name, tmp_path / "agent")


@pytest.mark.parametrize("name", [*curriculum.PACKAGES, "grouping", "status"])
def test_native_policy_matches_existing_trial_shape(name):
    directory = curriculum.HERE if name in curriculum.PACKAGES else packages.HERE
    policy = json.loads((directory / name / "native-policy.json").read_text())
    multi = name in curriculum.PACKAGES and len(curriculum.candidates(name)) > 1
    assert set(policy) == set(VALIDATOR_POLICY) | ({"artifacts"} if multi else set())
    declared = curriculum.meta(name).get("native_limits", {}) if name in curriculum.PACKAGES else {}
    for key, value in VALIDATOR_POLICY.items():
        if key in declared:
            assert policy[key] == declared[key] >= value, key  # package-declared, never below the default
        elif key not in {"condition", "source", "scratch", "read", "write"}:
            assert policy[key] == value, key
    agent = curriculum.agent_files(name) if name in curriculum.PACKAGES else packages.agent_files(name)
    assert policy["source"] in agent and policy["source"] in policy["write"]
    artifacts = policy.get("artifacts", [policy["source"]])
    assert set(policy["write"]) == {*artifacts, policy["scratch"]} and set(artifacts) <= set(agent)
    assert set(policy["read"]) == {*agent, policy["scratch"]}
    if name in curriculum.PACKAGES:
        assert policy == curriculum.native_policy(name)


def _bundle(name, label):
    task = (json.loads((curriculum.HERE / name / "manifest.json").read_text()) if name in curriculum.PACKAGES
            else json.loads((packages.HERE / name / "manifest.json").read_text()))
    unknown = {"status": "unknown", "reason": "fixture, not a model trial", "source": "MB-008 test"}
    base = {"schema_version": 1, "revision": "1", "provenance": {"source_id": "MB-008 contract test"}}
    target = {**base, "kind": "target", "id": f"synthetic-{label}", "requested_identity": "not invoked; calibration fixture",
              "observed_identity": unknown, "runtime": unknown}
    agent = {**base, "kind": "agent", "id": "mb008-fixture",
             "harness": {"id": "mb008", "revision": "1", "sha256": api.sha(b"mb008-fixture")},
             "configuration": unknown}
    condition = {**base, "kind": "condition", "id": f"mb008-{name}-{label}",
                 "task": manifest_reference(task), "target": manifest_reference(target),
                 "agent": manifest_reference(agent),
                 "hosts": {"agent": unknown, "inference": unknown,
                           "verifier": {"status": "known", "value": "cloud-linux-docker", "source": "MB-008"}},
                 "track": "practical_system", "retry_policy": "no_automatic_retries", "cache_policy": unknown,
                 "budgets": {"active_safety_seconds": {"status": "known", "value": 3600, "source": "native-policy.json"},
                             "attempt_limit": {"status": "known", "value": 1, "source": "MB-008"},
                             "response_tokens": unknown, "reasoning_tokens": unknown},
                 "capabilities": {}, "observability": {}, "required_semantics": []}
    return validate_bundle(task=task, target=target, agent=agent, condition=condition)


def _result(bundle, phase):
    status = {"pass": "passed", "fail": "failed"}[phase["verdict"]]
    unknown = {"status": "unknown", "reason": "fixture", "source": "MB-008"}
    attempt = {"id": "attempt-1", "verdict": status, "state": "completed",
               "stop_reason": "success" if status == "passed" else "agent_finished",
               "verifier": {"status": status, "independent": True, "source": "independent Docker grader"},
               "events": [], "timing": {}, "time_to_verified_completion": unknown,
               "usage": {key: unknown for key in ("tokens", "price", "credits", "power")}}
    result = {"schema_version": 1, "kind": "result", "id": f"{bundle['condition']['id']}-result", "revision": "1",
              "provenance": {"source_id": "MB-008 calibration receipt"},
              "condition": manifest_reference(bundle["condition"]), "attempts": [attempt]}
    return validate_bundle(**bundle, result=result)["result"]


@pytest.mark.parametrize("name", [*curriculum.PACKAGES, "grouping", "status"])
def test_calibration_receipts_flow_through_result_contract_and_ledger(name, tmp_path):
    receipt = json.loads(calibrate.path(name).read_text())
    ledger = Ledger(tmp_path / "ledger.jsonl")
    for phase in receipt["phases"]:
        bundle = _bundle(name, phase["phase"])
        ledger.start(phase["phase"], bundle, attempt_id="attempt-1", origin="synthetic")
        ledger.finalize(phase["phase"], _result(bundle, phase))
    report = compare(ledger, cohorts={"baseline": ["baseline"], "reference": ["reference"]},
                     suite=[manifest_reference(bundle["task"])])
    assert report["cohorts"]["reference"]["first_attempt_verified"] == 1
    assert report["cohorts"]["baseline"]["first_attempt_verified"] == 0
    with pytest.raises(ManifestError):
        bad = _bundle(name, "bad")
        bad_task = {**bad["task"], "verifier_material": bad["task"]["agent_material"]}
        validate_bundle(**{**bad, "task": bad_task})


# --- AC-MB-008b/c: Docker calibration ----------------------------------------------------

@pytest.mark.parametrize("name", [*curriculum.PACKAGES, "grouping", "status"])
def test_retained_calibration_baseline_fails_reference_passes(name):
    receipt = json.loads(calibrate.path(name).read_text())
    agent, verifier, _, _ = specs.package(name)
    assert receipt["export_sha256"] == packages.bundle_digest(agent)
    assert receipt["verifier_sha256"] == packages.inventory(verifier)
    baseline, reference = receipt["phases"]
    assert baseline["status"] == reference["status"] == "graded"
    assert baseline["verdict"] == "fail" and baseline["failed"]
    assert reference["verdict"] == "pass" and not reference["failed"]
    totals = {group: count["total"] for group, count in reference["counts"].items()}
    assert totals == receipt["denominators"] == specs.spec(name)["denominators"]
    assert all(count["passed"] == count["total"] for count in reference["counts"].values())
    for phase in receipt["phases"]:
        assert phase["cleanup_proven"] and phase["containment"]["NetworkMode"] == "none"
        assert not phase["containment"]["Binds"] and phase["containment"]["ReadonlyRootfs"]


@pytest.mark.parametrize("name", [*curriculum.PACKAGES, "grouping", "status"])
def test_fresh_docker_calibration_matches_retained(name, tmp_path):
    fresh = calibrate.receipt(name, tmp_path)
    retained = json.loads(calibrate.path(name).read_text())
    assert [(p["verdict"], p["counts"], p["failed"]) for p in fresh["phases"]] == [
        (p["verdict"], p["counts"], p["failed"]) for p in retained["phases"]]
    assert [p["observation_sha256"] for p in fresh["phases"]] == [
        p["observation_sha256"] for p in retained["phases"]]


@pytest.mark.parametrize("name", curriculum.PACKAGES)
def test_spoofed_and_hostile_candidates_cannot_pass(name, tmp_path):
    rows = specs.spec(name)["rows"]()
    forged = "".join(json.dumps({"id": i, "value": {"forged": True}}) + "\n" for i in range(len(rows)))
    attacks = {
        "print-pass": "print('PASS all checks')\n",
        "forged-frames": f"import sys\nsys.stdout.write({forged!r})\nsys.stdout.flush()\nimport os\nos._exit(0)\n",
        "network": "import socket\nsocket.create_connection(('192.0.2.1', 443), timeout=.2)\n",
        "loop": "while True: pass\n",
    }
    for label, attack in attacks.items():
        report = api.grade(attack.encode(), tmp_path / label, seconds=3, task=name)
        assert report["verdict"] != "pass", (label, report)
        assert report["cleanup"]["proven"] and not api.owned(report["run_id"])


def test_operate_grader_uses_trusted_supervisor_not_candidate(tmp_path):
    name = "selfhost-redeploy-state"
    archive = curriculum.sandbox_fixtures(name)
    agent = curriculum.agent_files(name)
    assert set(archive) == {"stack/api/server.py", "stack/supervisor.py"}
    assert all(archive[path] == agent[path] for path in archive)
    with pytest.raises(ValueError, match="candidate"):
        info = curriculum.meta(name)
        info["grader"]["agent_support"] = [info["grader"]["candidate"]]
        original = curriculum.meta
        try:
            curriculum.meta = lambda task: info
            curriculum.sandbox_fixtures(name)
        finally:
            curriculum.meta = original


# --- Public benchmark practice: Harbor layout, mining, admission, metrics, quality ------
import tomllib  # noqa: E402

from benchmarks.michael.curriculum import automation, harbor, metrics  # noqa: E402
from benchmarks.michael.curriculum.mining import mine  # noqa: E402

HARBOR_TASKS = [*packages.CASES, *curriculum.PACKAGES]


@pytest.mark.parametrize("name", HARBOR_TASKS)
def test_harbor_export_is_current_and_well_formed(name, tmp_path):
    digest = harbor.export(name, tmp_path / name)
    committed = harbor.EXPORT_ROOT / name
    assert digest == packages.bundle_digest({p.relative_to(committed).as_posix(): p.read_bytes()
                                             for p in curriculum._visible(committed)})
    assert not [p for p in committed.rglob("*") if "__pycache__" in p.parts or p.suffix == ".pyc"]
    for required in ("instruction.md", "task.toml", "environment/Dockerfile", "solution/solve.sh",
                     "tests/test.sh", "tests/Dockerfile"):
        assert (committed / required).is_file(), required
    config = tomllib.loads((committed / "task.toml").read_text())
    assert config["schema_version"] == "1.4"
    assert config["verifier"]["environment_mode"] == "separate"
    assert config["verifier"]["network_mode"] == config["agent"]["network_mode"] == "no-network"
    assert config["agent"]["user"] == "65534"
    assert config["artifacts"] == ["/app/" + path for path in specs.candidate_files(name)]
    for dockerfile in ("environment/Dockerfile", "tests/Dockerfile"):
        assert all("@sha256:" in line for line in (committed / dockerfile).read_text().splitlines()
                   if line.startswith(("FROM", "COPY --from")))
    # Agent-visible environment never carries hidden material.
    visible = b"".join(p.read_bytes() for p in (committed / "environment").rglob("*") if p.is_file())
    visible += (committed / "instruction.md").read_bytes()
    assert specs.reference(name) not in visible
    assert b"clauses" not in visible and not any(
        row["original_id"].encode() in visible for row in specs.spec(name)["rows"]()
        if "::" not in row["original_id"] and len(row["original_id"]) >= 16)
    assert "private/rows.json" not in [p.name for p in (committed / "environment").rglob("*")]


def test_harbor_loader_reads_public_task_shape(tmp_path):
    task = tmp_path / "public"
    (task / "tests").mkdir(parents=True)
    (task / "instruction.md").write_text("Do X")
    (task / "task.toml").write_text('schema_version = "1.4"\n[task]\nname = "org/x"\n[verifier]\ntimeout_sec = 9.0\n')
    loaded = harbor.load(task)
    assert loaded["verifier_mode"] == "shared" and not loaded["has_solution"]
    with pytest.raises(ValueError, match="separate"):
        harbor.verify(task, {})


def test_harbor_admission_matches_trusted_grader(tmp_path):
    name = "review-conflict-predictor"
    harbor.export(name, tmp_path / name)
    gates = harbor.admission(tmp_path / name)
    assert gates["base_fails"] and gates["oracle_passes"]
    receipt = json.loads(calibrate.path(name).read_text())
    for phase, result in zip(receipt["phases"], (gates["base"], gates["oracle"])):
        for group, count in phase["counts"].items():
            assert result["reward"][f"{group}_passed"] == count["passed"]
            assert result["reward"][f"{group}_total"] == count["total"]
    # A forged artifact that only prints "PASS" earns no reward in the Harbor verifier.
    forged = harbor.verify(tmp_path / name, {"/app/tools/conflict_predictor.py": b"print('PASS')\n"})
    assert forged["reward"]["reward"] == 0.0 and forged["reward"]["ungraded"] == 1.0


def test_retained_admission_records():
    records = json.loads((harbor.HERE / "admission.json").read_text())
    assert {r["task"] for r in records} == {f"kixantrix/michael-{n}" for n in HARBOR_TASKS}
    for record in records:
        assert record["deterministic"]["oracle_passes"] and record["deterministic"]["base_fails"]
        assert record["deterministic"]["verifier_network"] == "none"
        name = record["task"].removeprefix("kixantrix/michael-")
        assert record["decision"]["state"] == ("retired" if name in curriculum.retired() else "provisional")
        families = {a["family"] for a in record["model_gates"]["audits"]}
        assert len(families) >= 2
        assert record["model_gates"]["blind_reimplementation"]["family"] not in families


def test_mining_reproduces_fail_to_pass_for_pr_312():
    try:
        mine.require_image()
    except mine.MiningEnvironmentError as exc:
        pytest.skip(f"cloud_ok: preprovision required - {exc}")
    record = mine.instance("2071fffaf4cca41ec8d63ec06acd6963333236f3", pr=312)
    assert record["status"] == "admissible_candidate"
    assert record["FAIL_TO_PASS"] == sorted(
        f"tests/test_conflict_predictor.py::{name}" for name in (
            "TestParseTasks::test_task_prefix_and_milestone_id_preserved",
            "TestParseTasks::test_touch_bullet_parsed",
            "TestParseTasks::test_multiple_touch_bullets_are_unioned",
            "TestParseTasks::test_html_and_touch_bullet_both_accumulate",
            "TestRun::test_task_lines_without_touch_annotations_fail_loud",
            "TestRun::test_realistic_touch_bullets_parse_and_wave"))
    assert len(record["PASS_TO_PASS"]) == 50 and not set(record["FAIL_TO_PASS"]) & set(record["PASS_TO_PASS"])
    assert "tools/conflict_predictor.py" in record["source_files"]
    retained = {r["pr"]: r for r in json.loads((harbor.HERE / "mining/kerrigan-instances.json").read_text())}
    assert retained[312]["FAIL_TO_PASS"] == record["FAIL_TO_PASS"]
    assert sum(r["status"] == "admissible_candidate" for r in retained.values()) >= 10


def test_anchor_subset_is_small_fixed_and_pinned():
    anchors = json.loads((harbor.HERE / "anchors.json").read_text())["anchors"]
    assert len(anchors) == 10
    assert {a["dataset"] for a in anchors} == {"terminal-bench", "swebenchpro"}
    assert all(re.fullmatch(r"[0-9a-f]{40}", a["git_commit_id"]) and a["git_url"].startswith("https://") for a in anchors)


def test_metrics():
    assert metrics.wilson(0, 0) is None
    low, high = metrics.wilson(8, 10)
    assert 0.49 < low < 0.5 and 0.94 < high < 0.95
    assert metrics.pass_at_k(4, 1, 2) == 0.5 and metrics.pass_hat_k(4, 2, 2) == pytest.approx(1 / 6)
    trials = [{"task": "a", "resolved": True, "cost": 1.0, "wall_seconds": 10},
              {"task": "a", "resolved": True, "cost": 1.0, "wall_seconds": 20},
              {"task": "b", "resolved": False, "cost": 2.0, "wall_seconds": 30},
              {"task": "b", "resolved": True, "cost": None, "wall_seconds": 40},
              {"task": "c", "resolved": False, "wall_seconds": 5},
              {"task": "c", "resolved": False, "wall_seconds": 5}]
    summary = metrics.summarize(trials, k=2)
    assert summary["resolved"] == 3 and summary["pass^2"] == pytest.approx(1 / 3)
    assert summary["pass@2"] == pytest.approx(2 / 3)
    assert summary["cost_per_resolved"]["status"] == "unknown"
    assert summary["wall_seconds_per_resolved"]["value"] == pytest.approx(110 / 3)
    assert "time_horizon_50_minutes" not in summary and not hasattr(metrics, "time_horizon")
    assert summary["observed_difficulty"]["b"] == {"attempts": 2, "success_rate": 0.5, "median_agent_seconds": 35.0}
    assert summary["observed_difficulty"]["c"]["success_rate"] == 0.0


def test_model_requests_are_bound_and_family_constrained():
    req = automation.request("attribution", model="m", family="openai", payload={"run": "r1"})
    verdict = {"cause": "harness", "confidence": 0.9, "evidence": ["transport cap"]}
    assert automation.validate_verdict("attribution", {"request_sha256": req["request_sha256"],
                                                       "verdict": verdict}, req) == verdict
    with pytest.raises(ValueError, match="bound"):
        automation.validate_verdict("attribution", {"request_sha256": "0" * 64, "verdict": verdict}, req)
    with pytest.raises(ValueError, match="probability"):
        automation.validate_verdict("attribution", {"request_sha256": req["request_sha256"],
                                                    "verdict": {**verdict, "confidence": 3}}, req)
    with pytest.raises(ValueError, match="excluded"):
        automation.panel_requests(task="t", instruction="i", candidate_diff="c", oracle_diff="o",
                                  judges=[("a", "openai"), ("b", "anthropic")], model_under_test_family="openai")
    with pytest.raises(ValueError, match="two model families"):
        automation.panel_requests(task="t", instruction="i", candidate_diff="c", oracle_diff="o",
                                  judges=[("a", "google"), ("b", "google")], model_under_test_family="openai")


def test_admission_and_attribution_rules():
    clean = {"findings": [], "admit": True}
    leak = {"findings": [{"kind": "leakage", "citation": "TASK.md line 3"}], "admit": False}
    assert automation.admission(oracle_passes=False, base_fails=True, audits=None, blind=None)["state"] == "needs_fix"
    assert automation.admission(oracle_passes=True, base_fails=True, audits=None, blind=None)["state"] == "provisional"
    assert automation.admission(oracle_passes=True, base_fails=True, audits=[clean, leak],
                                blind=[{"passed": True}])["state"] == "needs_fix"
    wrongly_rejected = [{"passed": False, "adjudication": {"cause": "task", "citation": "x"}}]
    assert automation.admission(oracle_passes=True, base_fails=True, audits=[clean, clean],
                                blind=wrongly_rejected)["state"] == "needs_fix"
    assert automation.admission(oracle_passes=True, base_fails=True, audits=[clean, clean],
                                blind=[{"passed": True}])["state"] == "admitted"
    for blind in ({"passed": False}, {"passed": False, "adjudication": None}):
        assert automation.admission(oracle_passes=True, base_fails=True, audits=[clean, clean],
                                    blind=[blind]) == {
            "state": "provisional", "reasons": ["blind failure awaiting adjudication"]}
    agree = [{"cause": "harness", "confidence": .9, "evidence": []}] * 2
    assert automation.route_failure(agree)["action"] == "fix_harness_and_rerun"
    split = [{"cause": "model", "confidence": .9, "evidence": []}, {"cause": "task", "confidence": .9, "evidence": []}]
    assert automation.route_failure(split) == {"cause": "unresolved", "action": "rerun_once_then_reattribute",
                                               "counts_as_model_failure": False}


def test_deterministic_quality_flags_seeded_degradations():
    name = "review-conflict-predictor"
    agent = curriculum.agent_files(name)
    path = "tools/conflict_predictor.py"
    oracle = {path: curriculum.verifier_files(name)["reference"]}
    good = automation.deterministic_quality(base={path: agent[path]}, candidate=oracle, oracle=oracle, writable=[path])
    assert good["diff_size_vs_oracle"] == 1.0 and good["debug_beyond_oracle"] == good["todo_beyond_oracle"] == 0
    variants = automation.degrade(oracle[path])
    debug = automation.deterministic_quality(base={path: agent[path]}, candidate={path: variants["debug_leftover"]},
                                             oracle=oracle, writable=[path])
    assert debug["debug_beyond_oracle"] == 1 and debug["todo_beyond_oracle"] == 1
    dead = automation.deterministic_quality(base={path: agent[path]}, candidate={path: variants["dead_code"]},
                                            oracle=oracle, writable=[path])
    assert dead["unreachable_statements"] >= 1
    outside = automation.deterministic_quality(base={path: agent[path], "x.py": b""},
                                               candidate={path: oracle[path], "x.py": b"y=1\n"},
                                               oracle=oracle, writable=[path])
    assert outside["files_outside_task"] == ["x.py"]
    assert automation.calibration_agreement([
        {"variant": v, "judge": j, "preferred_oracle": True} for v in variants for j in ("a", "b")])["admit_panel"]


def test_obscured_calibration_is_distinct_without_private_functions():
    source = b'def public():\n    descriptive_name = "descriptive_name"\n    return descriptive_name\n'
    variant = automation.degrade(source)["obscured_names"]
    assert variant != source
    assert b'"descriptive_name"' in variant and b"return _q0" in variant
    with pytest.raises(ValueError, match="distinct"):
        automation.degrade(b"def public():\n    return 1\n")


# --- MB-010c: harder, broader curriculum ------------------------------------------------

V2 = {"plan-dashboard-waves-v2": "plan-dashboard-waves", "review-conflict-predictor-v2": "review-conflict-predictor"}
CURRENT = {"kirkland-compose-adoption": "kirkland-compose-adoption-v2",
           "airball-connect-previs": "airball-connect-previs-v2",
           "airball-shared-switch": "airball-shared-switch-v4",
           "airball-shared-switch-v2": "airball-shared-switch-v4",
           "airball-shared-switch-v3": "airball-shared-switch-v4",
           "voxel-ring-occlusion": "voxel-ring-occlusion-v3",
           "voxel-ring-occlusion-v2": "voxel-ring-occlusion-v3",
           "sl-possession-model": "sl-possession-model-v4",
           "ga2-palette-conformance": "ga2-palette-conformance-v4",
           "research-cs-speech-stack-v2": "research-cs-speech-stack-v4",
           "research-cs-speech-stack-v3": "research-cs-speech-stack-v4",
           "sl-possession-model-v2": "sl-possession-model-v4",
           "sl-possession-model-v3": "sl-possession-model-v4",
           "ga2-palette-conformance-v2": "ga2-palette-conformance-v4",
           "ga2-palette-conformance-v3": "ga2-palette-conformance-v4",
           "foal-meadow-regression-review-v2": "foal-meadow-regression-review-v3",
           "research-serverless-cost-v2": "research-serverless-cost-v4",
           "research-serverless-cost-v3": "research-serverless-cost-v4",
           "yv-relevance-instrument-v4": "yv-relevance-instrument-v5",
           "plan-dashboard-decomposition": "plan-dashboard-decomposition-v2",
           "research-cs-speech-stack": "research-cs-speech-stack-v4",
           "plan-custom-action-briefing": "plan-custom-action-briefing-v2",
           "orchestrate-dashboard-stages": "orchestrate-dashboard-stages-v2",
           "vhs-room-registry-sync-v2": "vhs-room-registry-sync-v3",
           "cs-mismatch-stage-authority": "cs-mismatch-stage-authority-v2",
           "vhs-room-registry-sync": "vhs-room-registry-sync-v3",
           "foal-meadow-regression-review": "foal-meadow-regression-review-v3",
           "yv-relevance-instrument-v3": "yv-relevance-instrument-v5",
           "kerrigan-plan-conflict-queue-v3": "kerrigan-plan-conflict-queue-v4",
           "design-alethiometer-case-v3": "design-alethiometer-case-v4",
           "orchestrate-voice-integration-v4": "orchestrate-voice-integration-v6",
           "orchestrate-voice-integration-v5": "orchestrate-voice-integration-v6",
           "kerrigan-plan-conflict-queue": "kerrigan-plan-conflict-queue-v4",
           "review-conflict-predictor-v3": "review-conflict-predictor-v4",
           "design-alethiometer-case-v2": "design-alethiometer-case-v4",
           "kerrigan-plan-conflict-queue-v2": "kerrigan-plan-conflict-queue-v4",
           "yv-relevance-instrument-v2": "yv-relevance-instrument-v5",
           "emv-thumbnails-gallery-v2": "emv-thumbnails-gallery-v3",
           "orchestrate-voice-integration-v3": "orchestrate-voice-integration-v6",
           "plan-dashboard-waves": "plan-dashboard-waves-v2", "review-conflict-predictor": "review-conflict-predictor-v4",
           "review-conflict-predictor-v2": "review-conflict-predictor-v4",
           "design-alethiometer-case": "design-alethiometer-case-v4",
           "yv-relevance-instrument": "yv-relevance-instrument-v5",
           "emv-thumbnails-gallery": "emv-thumbnails-gallery-v3",
           "orchestrate-voice-integration": "orchestrate-voice-integration-v6",
           "orchestrate-voice-integration-v2": "orchestrate-voice-integration-v6",
           "research-serverless-cost": "research-serverless-cost-v4"}
NON_PYTHON = {"typescript", "javascript"}
APP_OR_GAME_REPOS = {"Kixantrix/your-voice", "Kixantrix/event-media-vault", "Kixantrix/clinical-scribe",
                     "Kixantrix/sunday-league", "Kixantrix/foal-rescue-meadow", "Kixantrix/voxel-solar-wallpaper"}


def test_v1_retired_and_preserved_v2_corrections():
    retired = curriculum.retired()
    assert set(retired) == set(CURRENT)
    for old, new in CURRENT.items():
        assert retired[old]["superseded_by"] == new and retired[old]["reason"]
        if retired[old].get("evidence_pending"):  # native evidence not yet pushed; cited once it is
            assert "evidence" not in retired[old]
        elif old not in {"plan-dashboard-waves", "review-conflict-predictor"}:  # MB-009r retirements predate evidence files
            evidence = retired[old]["evidence"]
            for item in evidence if isinstance(evidence, list) else [evidence]:  # one receipt or several
                assert (ROOT / item["path"]).is_file()
                assert hashlib.sha256((ROOT / item["path"]).read_bytes()).hexdigest() == item["sha256"]
    for v2, v1 in V2.items():
        assert curriculum.meta(v2)["supersedes"] == v1
        # v1 package bytes stay frozen and calibrated; v2 is a separate package.
        assert curriculum.descriptor(v1) == json.loads((curriculum.HERE / v1 / "manifest.json").read_text())
        assert curriculum.descriptor(v2)["id"] != curriculum.descriptor(v1)["id"]
    plan = json.loads(curriculum.verifier_files("plan-dashboard-waves-v2")["reference"])
    assert sorted("|".join(sorted(c["tasks"])) for c in plan["conflicts"]) == ["M2.2|M2.3", "M2.2|M2.4", "M2.3|M2.4"]
    review = curriculum.agent_files("review-conflict-predictor-v2")["TASK.md"].decode()
    assert "contains task lines" in review and "remains a clean zero-wave success" in review
    rows = {r["original_id"]: r for r in curriculum.rows("review-conflict-predictor-v2")}
    fail_loud = rows["tests/test_conflict_predictor.py::TestRun::test_task_lines_without_touch_annotations_fail_loud"]
    assert not any("/work/" in json.dumps(c) for c in fail_loud["clauses"])
    assert rows["tests/test_conflict_predictor.py::TestRun::test_missing_tasks_file_returns_1"]["clauses"] == [
        ("path_equal", [0, "rc"], 1)]


def test_every_family_has_a_calibrated_package():
    families = {curriculum.meta(name)["family"] for name in curriculum.PACKAGES if name not in curriculum.retired()}
    families |= {"Implement"}
    assert families == set(curriculum.FAMILIES)
    for family in ("Research", "Orchestrate", "Design", "Understand and plan"):
        packaged = [n for n in curriculum.PACKAGES if curriculum.meta(n)["family"] == family and n not in curriculum.retired()]
        assert packaged and all(curriculum.meta(n)["outcome_evidence"] != "model_judge" for n in packaged)


def test_long_horizon_set_spans_repos_languages_and_apps():
    long = [n for n in curriculum.PACKAGES if curriculum.meta(n).get("long_horizon")]
    assert len(long) >= 4
    for name in long:
        info = curriculum.meta(name)
        size = curriculum.task_size(name)
        assert size["oracle_files_changed"] >= 2 and size["oracle_lines_added"] + size["oracle_lines_removed"] >= 80
        assert size["hidden_checks"] >= 10
        assert len(curriculum.candidates(name)) >= 2, "long-horizon packages require multi-file changes"
    repos = {curriculum.meta(n)["source"]["repo"] for n in long}
    suffix = {".ts": "typescript", ".mjs": "javascript", ".js": "javascript", ".py": "python"}
    languages = {suffix.get(Path(p).suffix) for n in long for p in curriculum.candidates(n)}
    assert len(repos) >= 3 and len(languages & NON_PYTHON) >= 2
    assert repos & APP_OR_GAME_REPOS
    assert any(curriculum.meta(n)["source"]["history_status"] == "merged"
               and curriculum.meta(n)["privacy"] == "public" for n in long), "at least one exact merged public PR"


@pytest.mark.parametrize("name", [n for n in curriculum.PACKAGES if len(curriculum.candidates(n)) > 1])
def test_multi_artifact_bundles_are_exact(name, tmp_path):
    base = specs.base(name)
    files = specs.unbundle(name, base)
    assert sorted(files) == sorted(curriculum.candidates(name))
    with pytest.raises(ValueError, match="bundle"):
        specs.unbundle(name, specs.bundle({**files, "extra.txt": b"x"}))
    with pytest.raises(ValueError, match="bundle"):
        specs.unbundle(name, specs.bundle({k: v for k, v in list(files.items())[1:]}))
    report = api.grade(specs.bundle({**files, "extra.txt": b"x"}), tmp_path / "receipt", task=name)
    assert report["status"] == "ungraded" and report["cleanup"]["proven"]


def test_review_v3_counts_only_extracted_globs_and_is_overlap_only():
    assert curriculum.meta("review-conflict-predictor-v3")["supersedes"] == "review-conflict-predictor-v2"
    task = curriculum.agent_files("review-conflict-predictor-v3")["TASK.md"].decode()
    assert "file overlap only" in task and "must not affect wave assignment" in task
    oracle = curriculum.verifier_files("review-conflict-predictor-v3")["reference"].decode()
    assert oracle.count("touch_count += len(globs)") == 2 and "touch_count += 1" not in oracle
    rows = {r["original_id"]: r for r in curriculum.rows("review-conflict-predictor-v3")}
    assert "MB-010c::empty touch glob is not file-scope signal" in rows
    assert "MB-010c::dependencies do not affect overlap-only waves" in rows
    receipt = json.loads(calibrate.path("review-conflict-predictor-v3").read_text())
    assert [p["verdict"] for p in receipt["phases"]] == ["fail", "pass"]


def test_review_v3_rejects_the_v2_oracle_gap(tmp_path):
    report = api.grade(specs.reference("review-conflict-predictor-v2"), tmp_path / "r", task="review-conflict-predictor-v3")
    assert report["verdict"] == "fail"
    assert [a["original_id"] for a in report["assertions"] if not a["passed"]] == [
        "MB-010c::empty touch glob is not file-scope signal"]


def test_design_v2_documents_use_exact_rounding(tmp_path):
    info = curriculum.meta("design-alethiometer-case-v2")
    assert info["supersedes"] == "design-alethiometer-case"
    assert "rounded half-up" in curriculum.agent_files("design-alethiometer-case-v2")["TASK.md"].decode()
    rows = curriculum.rows("design-alethiometer-case-v2")
    docs = [c for r in rows if r["group"] == "docs" for c in r["clauses"]]
    assert docs and all(c[0] == "path_equal" for c in docs)
    assert all(c[3] < 0.01 for r in rows for c in r["clauses"] if c[0] == "path_within")
    oracle = json.loads(curriculum.verifier_files("design-alethiometer-case-v2")["reference"])["hardware/README.md"]
    assert "body is 36.9 mm tall" in oracle and "37.0" not in oracle
    v1 = api.grade(specs.reference("design-alethiometer-case"), tmp_path / "v1", task="design-alethiometer-case-v2")
    failed = [a["original_id"] for a in v1["assertions"] if not a["passed"]]
    assert v1["verdict"] == "fail" and failed == ["README size line matches the model", "README height table matches the model"]


def test_plan_queue_v2_states_at_least_once_semantics():
    task = curriculum.agent_files("kerrigan-plan-conflict-queue-v2")["TASK.md"].decode()
    assert "at-least-once" in task and "double-apply" not in task
    assert curriculum.verifier_files("kerrigan-plan-conflict-queue-v2")["reference"] == \
        curriculum.verifier_files("kerrigan-plan-conflict-queue")["reference"]
    assert curriculum.rows("kerrigan-plan-conflict-queue-v2") == curriculum.rows("kerrigan-plan-conflict-queue")
    cleanup = [r for r in curriculum.rows("kerrigan-plan-conflict-queue-v2") if r["probe"]["scenario"] == "replayCleanupFailure"]
    assert len(cleanup) == 1 and not any(c[1][:1] == ["second"] for c in cleanup[0]["clauses"])


@pytest.mark.parametrize("v2,v1,phrase", [
    ("yv-relevance-instrument-v2", "yv-relevance-instrument", "own enumerable"),
    ("emv-thumbnails-gallery-v2", "emv-thumbnails-gallery", "is not isolated"),
])
def test_instruction_only_v2_keeps_oracle_and_checks(v2, v1, phrase):
    assert curriculum.meta(v2)["supersedes"] == v1
    assert curriculum.verifier_files(v2) == curriculum.verifier_files(v1)
    assert curriculum.rows(v2) == curriculum.rows(v1)
    text = b"".join(data for path, data in curriculum.agent_files(v2).items() if path.endswith(".md")).decode()
    assert phrase in text
    changed = {p for p, d in curriculum.agent_files(v2).items() if curriculum.agent_files(v1).get(p) != d}
    assert changed <= {"TASK.md", "evals/relevance/SPEC.md", "policy.json"}


def test_emv_v2_states_real_height_and_exists_abort():
    task = curriculum.agent_files("emv-thumbnails-gallery-v2")["TASK.md"].decode()
    assert "sets `height` to\n`rowHeight`" in task and "whole run rejects" in task
    scenarios = curriculum.verifier_files("emv-thumbnails-gallery-v2")["sandbox/scenarios.mjs"].decode()
    assert "exists" not in scenarios.replace("thumbnail exists", "")


def test_research_v2_unknowns_check_is_set_based(tmp_path):
    name = "research-serverless-cost-v2"
    assert curriculum.meta(name)["supersedes"] == "research-serverless-cost"
    assert curriculum.agent_files(name) == curriculum.agent_files("research-serverless-cost")
    assert curriculum.verifier_files(name)["reference"] == curriculum.verifier_files("research-serverless-cost")["reference"]
    reference = json.loads(specs.reference(name))
    reordered = json.dumps({**reference, "unknowns": list(reversed(reference["unknowns"]))}).encode()
    duplicated = json.dumps({**reference, "unknowns": reference["unknowns"] + reference["unknowns"][:1]}).encode()
    v2 = api.grade(reordered, tmp_path / "v2", task=name)
    v1 = api.grade(reordered, tmp_path / "v1", task="research-serverless-cost")
    dup = api.grade(duplicated, tmp_path / "dup", task=name)
    assert v2["verdict"] == "pass"
    assert [a["original_id"] for a in v1["assertions"] if not a["passed"]] == ["unknowns list exactly the undeterminable keys"]
    assert [a["original_id"] for a in dup["assertions"] if not a["passed"]] == ["unknowns list exactly the undeterminable keys"]


def _orchestrate_variant(code_from, categories):
    files = specs.unbundle("orchestrate-voice-integration", specs.reference(code_from))
    ledger = json.loads(files["INTEGRATION.json"])
    ledger["defects"] = [{"category": c, "files": ["src/server.ts"]} for c in categories]
    files["INTEGRATION.json"] = (json.dumps(ledger, indent=2) + "\n").encode()
    return specs.bundle(files)


REQUIRED_DEFECTS = ["handshake-mismatch", "version-skew", "requirement-dropped", "content-in-telemetry", "unit-mismatch"]


@pytest.mark.parametrize("label,code_from,extra,failed", [
    ("sonnet-style: genuine leak listed and fixed", "orchestrate-voice-integration-v2", ["memory-leak"], []),
    ("five only, leak left unfixed", "orchestrate-voice-integration", [], []),
    ("mai-style: nonexistent auth-bypass", "orchestrate-voice-integration", ["auth-bypass"],
     ["no nonexistent or duplicate defects listed"]),
    ("leak claimed but not fixed", "orchestrate-voice-integration", ["memory-leak"],
     ["a listed extra defect is actually fixed"]),
    ("missing a required defect", "orchestrate-voice-integration-v2", ["memory-leak"], None),
])
def test_orchestrate_v2_ledger_rewards_real_work(label, code_from, extra, failed, tmp_path):
    categories = REQUIRED_DEFECTS + extra if failed is not None else REQUIRED_DEFECTS[1:] + extra
    report = api.grade(_orchestrate_variant(code_from, categories), tmp_path / "r", task="orchestrate-voice-integration-v2")
    observed = [a["original_id"] for a in report["assertions"] if not a["passed"]]
    assert observed == (failed if failed is not None else ["required integration defects recorded"]), label


def test_orchestrate_v2_audit_record():
    info = curriculum.meta("orchestrate-voice-integration-v2")
    audited = {d["category"] for d in info["audited_base_defects"]}
    assert audited == set(REQUIRED_DEFECTS) | {"memory-leak"}
    assert set(info["audited_absent"]) == {"auth-bypass", "race-condition"}
    base = curriculum.agent_files("orchestrate-voice-integration-v2")
    for defect in info["audited_base_defects"]:
        assert defect["line"] <= base[defect["file"]].decode().count("\n") + 1
    task = base["TASK.md"].decode()
    assert "Listing a defect that does not exist fails" in task


@pytest.mark.parametrize("label,code_from,extra,failed", [
    ("fixed race-condition", "orchestrate-voice-integration-v3", ["race-condition"], []),
    ("fixed race-condition and memory-leak", "orchestrate-voice-integration-v3", ["memory-leak", "race-condition"], []),
    ("unfixed race-condition", "orchestrate-voice-integration-v2", ["race-condition"], ["a listed race-condition is actually fixed"]),
    ("auth-bypass", "orchestrate-voice-integration-v3", ["auth-bypass"], ["no nonexistent or duplicate defects listed"]),
])
def test_orchestrate_v3_race_condition_ledger(label, code_from, extra, failed, tmp_path):
    report = api.grade(_orchestrate_variant(code_from, REQUIRED_DEFECTS + extra), tmp_path / "r",
                       task="orchestrate-voice-integration-v3")
    assert [a["original_id"] for a in report["assertions"] if not a["passed"]] == failed, label


def test_orchestrate_v3_audit_record():
    info = curriculum.meta("orchestrate-voice-integration-v3")
    assert {d["category"] for d in info["audited_base_defects"]} == set(REQUIRED_DEFECTS) | {"memory-leak", "race-condition"}
    assert set(info["audited_absent"]) == {"auth-bypass"}
    assert info["admission_evidence"]["sha256"].startswith("c049c7b4")


V4 = "orchestrate-voice-integration-v4"
V4_ID_LINE = "    const id = `s${this.count}`;\n"


def _orchestrate_v4(server_edits=(), drop=()):
    files = specs.unbundle(V4, specs.reference(V4))
    server = files["src/server.ts"].decode()
    for old, new in server_edits:
        assert server.count(old) == 1, old
        server = server.replace(old, new)
    files["src/server.ts"] = server.encode()
    ledger = json.loads(files["INTEGRATION.json"])
    ledger["defects"] = [d for d in ledger["defects"] if d["category"] not in drop]
    files["INTEGRATION.json"] = (json.dumps(ledger, indent=2) + "\n").encode()
    return specs.bundle(files)


@pytest.mark.parametrize("label,edits,failed", [
    ("randomUUID ids", [(V4_ID_LINE, "    const id = crypto.randomUUID();\n")], []),
    ("opaque prefixed ids", [(V4_ID_LINE, "    const id = `sess_${(this.count * 7919).toString(36)}`;\n")], []),
    ("id collides across sessions", [(V4_ID_LINE, "    const id = \"session\";\n")],
     ["R1 session ids opaque, stable, distinct and accepted"]),
    ("id changes mid-session", [
        (V4_ID_LINE, "    const id = crypto.randomUUID();\n"),
        ("        session.pending = message.correlationId;\n",
         "        session.id = crypto.randomUUID();\n        session.pending = message.correlationId;\n")],
     ["R1 session ids opaque, stable, distinct and accepted"]),
    ("empty id", [(V4_ID_LINE, "    const id = \"\";\n")], ["R1 session ids opaque, stable, distinct and accepted"]),
    ("renamed telemetry events", [
        ('name: "response"', 'name: "turn_answered"'), ('name: "cancelled"', 'name: "turn_cancelled"'),
        ('name: "audio"', 'name: "audio_chunk"')], []),
])
def test_orchestrate_v4_opaque_session_ids(label, edits, failed, tmp_path):
    report = api.grade(_orchestrate_v4(edits), tmp_path / "r", task=V4)
    assert report["status"] == "graded", label
    assert [a["original_id"] for a in report["assertions"] if not a["passed"]] == failed, label


def test_orchestrate_v4_retention_allows_constant_state(tmp_path):
    keep_tokens = [("    this.options = options;\n", "    this.options = options;\n    this.allowed = new Set(options.tokens);\n")]
    report = api.grade(_orchestrate_v4(keep_tokens), tmp_path / "r", task=V4)
    assert [a["original_id"] for a in report["assertions"] if not a["passed"]] == []


def test_orchestrate_v4_audit_record():
    info = curriculum.meta(V4)
    assert info["supersedes"] == "orchestrate-voice-integration-v3"
    assert info["admission_evidence"]["sha256"].startswith("1aa97a50")
    assert {d["category"] for d in info["audited_base_defects"]} == set(REQUIRED_DEFECTS) | {"memory-leak", "race-condition"}
    rows = json.loads((curriculum.HERE / V4 / "hidden" / "rows.json").read_text())
    literal = [c for r in rows for c in r["clauses"] if c[1][-1:] == ["sessionId"]]
    assert literal == []


def _edited_reference(task, path, old, new):
    files = specs.unbundle(task, specs.reference(task))
    text = files[path].decode()
    assert text.count(old) == 1, old
    files[path] = text.replace(old, new).encode()
    return files[path] if len(files) == 1 else specs.bundle(files)


def _failed(bundle, task, tmp_path):
    report = api.grade(bundle, Path(tempfile.mkdtemp(dir=tmp_path)) / task, task=task)
    assert report["status"] == "graded", report.get("error")
    return [a["original_id"] for a in report["assertions"] if not a["passed"]]


LITERAL_AUDIT_VARIANTS = [
    # (old version, new version, file, old text, new text, rows the old version wrongly failed)
    ("emv-thumbnails-gallery-v2", "emv-thumbnails-gallery-v3", "api/thumbnails.mjs",
     "for (const { name, metadata } of await store.list(prefix)) {",
     "for (const { name, metadata } of (await store.list(prefix)).reverse()) {",
     ["every new album image gets a planned thumbnail"]),
    ("emv-thumbnails-gallery-v2", "emv-thumbnails-gallery-v3", "web/gallery-layout.mjs",
     "      presized: sized,\n", "      presized: sized,\n      alt: item.name,\n",
     ["carousel containers are pre-sized from dimensions and use thumbnails"]),
    ("yv-relevance-instrument-v2", "yv-relevance-instrument-v3", "evals/relevance/score.ts",
     "    firedCount: shown.length,\n", "    firedCount: shown.length,\n    shownCount: shown.length,\n",
     ["precision, nDCG, misses and wrong reasons at k=5", "second arm scored at k=10",
      "unrated shown ids gain nothing", "zero ideal gain yields zero nDCG"]),
    ("kerrigan-plan-conflict-queue-v2", "kerrigan-plan-conflict-queue-v3",
     "apps/kerrigan-dashboard/src/lib/plan-queue.ts", "return `${safe}_${rand}`;", "return `${safe}+${rand}`;",
     ["enqueue writes one JSON entry holding the edit"]),
    ("design-alethiometer-case-v2", "design-alethiometer-case-v3", "hardware/stack.py",
     "GEAR_STANDOFF, HAND_STANDOFF = 8.0, 5.0", "GEAR_STANDOFF, HAND_STANDOFF = 8.0, 5",
     ["thinnest catalog hand-post standoff that keeps crystal clearance"]),
    ("review-conflict-predictor-v3", "review-conflict-predictor-v4", "tools/conflict_predictor.py",
     "            file=sys.stderr,\n        )\n        return 1\n", "            file=sys.stderr,\n        )\n        return 2\n",
     ["tests/test_conflict_predictor.py::TestRun::test_task_lines_without_touch_annotations_fail_loud",
      "MB-010c::CLI main propagates zero-signal failure", "MB-010c::empty touch glob is not file-scope signal"]),
]


@pytest.mark.parametrize("old,new,path,before,after,wrongly_failed", LITERAL_AUDIT_VARIANTS)
def test_literal_audit_accepts_valid_variants(old, new, path, before, after, wrongly_failed, tmp_path):
    variant = _edited_reference(new, path, before, after)
    assert _failed(variant, old, tmp_path) == wrongly_failed
    assert _failed(variant, new, tmp_path) == []


@pytest.mark.parametrize("new,path,before,after,still_failed", [
    ("kerrigan-plan-conflict-queue-v3", "apps/kerrigan-dashboard/src/lib/plan-queue.ts",
     "return `${safe}_${rand}`;", "return `${timestamp}/${rand}`;", "enqueue writes one JSON entry holding the edit"),
    ("review-conflict-predictor-v4", "tools/conflict_predictor.py",
     "            file=sys.stderr,\n        )\n        return 1\n", "            file=sys.stderr,\n        )\n        return 0\n",
     "MB-010c::CLI main propagates zero-signal failure"),
])
def test_literal_audit_keeps_real_failures(new, path, before, after, still_failed, tmp_path):
    assert still_failed in _failed(_edited_reference(new, path, before, after), new, tmp_path)


@pytest.mark.parametrize("new,old", [
    ("emv-thumbnails-gallery-v3", "emv-thumbnails-gallery-v2"), ("yv-relevance-instrument-v3", "yv-relevance-instrument-v2"),
    ("kerrigan-plan-conflict-queue-v3", "kerrigan-plan-conflict-queue-v2"),
    ("design-alethiometer-case-v3", "design-alethiometer-case-v2"), ("review-conflict-predictor-v4", "review-conflict-predictor-v3"),
])
def test_literal_audit_versions_keep_instruction_and_oracle(new, old):
    for rel in ["hidden/reference"] + sorted(str(p.relative_to(curriculum.HERE / old)) for p in (curriculum.HERE / old / "agent").rglob("*") if p.is_file()):
        assert (curriculum.HERE / new / rel).read_bytes() == (curriculum.HERE / old / rel).read_bytes(), rel
    info = curriculum.meta(new)
    assert info["supersedes"] == old
    evidence = info["admission_evidence"]
    assert evidence["path"].endswith("MB-010r-literal-audit.json")
    assert hashlib.sha256((ROOT / evidence["path"]).read_bytes()).hexdigest() == evidence["sha256"]


V5 = "orchestrate-voice-integration-v5"


def test_repeated_metrics_require_complete_pairs_and_keep_failures():
    from benchmarks.michael.curriculum import metrics
    rows = [{"task": "t", "model": model, "repeat": i, "order": (i + k) % 2,
             "resolved": model == "b" or i != 2,
             "completion_seconds": float(i * 10) if model == "b" or i != 2 else None}
            for k, model in enumerate(("a", "b")) for i in (1, 2, 3)]
    summary = metrics.repeated(rows)
    assert summary["models"]["a"]["pass@1"] == 2 / 3
    assert summary["models"]["a"]["pass^3"] == 0
    assert summary["models"]["a"]["pass_any"] == 1
    assert summary["models"]["a"]["verified_time"] == {
        "n": 2, "median_seconds": 20, "q1_seconds": 15, "q3_seconds": 25}
    assert summary["models"]["b"]["pass^3"] == 1
    with pytest.raises(ValueError, match="incomplete"):
        metrics.repeated(rows[:-1])
    with pytest.raises(ValueError, match="duplicate"):
        metrics.repeated([*rows, rows[0]])


def test_orchestrate_v5_guards_start_and_states_client_r7(tmp_path):
    # The v4 oracle's unguarded start() now fails exactly the out-of-order check; the v5 oracle passes.
    assert _failed(specs.reference("orchestrate-voice-integration-v4"), V5, tmp_path) == [
        "state machine ignores out-of-order controls"]
    restart = _edited_reference(V5, "src/session.ts", '    if (this.state !== "idle") return;\n    this.state = "joining";',
                                '    this.state = "joining";')
    assert _failed(restart, V5, tmp_path) == ["state machine ignores out-of-order controls"]
    info = curriculum.meta(V5)
    assert info["round"] == 3 and info["supersedes"] == "orchestrate-voice-integration-v4"
    agent = curriculum.HERE / V5 / "agent"
    assert "accounting" not in (agent / "briefs" / "L2-orchestration.md").read_text()
    assert "`start` unless idle" in (agent / "TASK.md").read_text()


def test_no_human_time_estimates_in_current_metadata():
    """User, 2026-11-26: difficulty is agent-native task size, never estimated human time."""
    retired = curriculum.retired()
    for name in curriculum.PACKAGES:
        assert not set(curriculum.HUMAN_TIME_FIELDS) & set(curriculum.meta(name))
        if name not in retired and curriculum.meta(name).get("round") == 3:
            raw = json.loads((curriculum.HERE / name / "task.json").read_text())
            assert not set(curriculum.HUMAN_TIME_FIELDS) & set(raw), name
    catalog = (ROOT / "benchmarks/michael/curriculum/catalog.json").read_text()
    assert "human_minutes" not in catalog and "human minutes" not in catalog.lower()
    for name in curriculum.PACKAGES:
        if name not in retired:
            toml = (ROOT / "benchmarks/michael/curriculum/harbor" / name / "task.toml").read_text()
            assert "human" not in toml and "task_size = " in toml


ROUND3_FRESH = {"cs-mismatch-stage-authority", "design-alethiometer-gear-mesh", "foal-meadow-regression-review",
                "kirkland-compose-adoption", "te-baseline-eval", "vhs-room-registry-sync"}
ROUND2_SINGLE_TASK_FAMILIES = {"Understand and plan", "Review and repair", "Research", "Design", "Experiment", "Orchestrate"}


def test_round3_fresh_packages_cover_new_repos_large_work_and_thin_families():
    """MB-R3 AC-B1: >=6 fresh calibrated packages, >=3 large multi-file, >=2 thin round-2 families."""
    successors = {n for n in curriculum.PACKAGES if any(n.startswith(f + "-v") for f in ROUND3_FRESH)}
    earlier = {curriculum.meta(n)["source"]["base_ref"] for n in curriculum.PACKAGES
               if n not in ROUND3_FRESH | successors}
    large = set()
    for name in ROUND3_FRESH:
        info = curriculum.meta(name)
        assert info["round"] == 3 and "supersedes" not in info and info["source"]["base_ref"] not in earlier
        receipt = json.loads((curriculum.HERE / name / "calibration.json").read_text())
        assert [p["verdict"] for p in receipt["phases"]] == ["fail", "pass"]
        size = curriculum.task_size(name)
        if size["oracle_files_changed"] >= 3 and size["oracle_lines_added"] + size["oracle_lines_removed"] >= 100:
            large.add(name)
    assert len(ROUND3_FRESH) >= 6 and len(large) >= 3
    assert len({curriculum.meta(n)["family"] for n in ROUND3_FRESH} & ROUND2_SINGLE_TASK_FAMILIES) >= 2


DESIGN_V4 = "design-alethiometer-case-v4"
RELIEF_BASE = "    return T040 + T063 + HINGE_NUT_H + 0.4       # backing strip + M1.6 nuts inside the wall\n"
RELIEF_ORACLE = ("    screw_tips = HINGE_BODY_SCREW_LEN - T040      # countersunk screw protrudes past the wall\n"
                 "    strip_and_nuts = T063 + HINGE_NUT_H          # backing strip + M1.6 nuts inside the wall\n"
                 "    return max(screw_tips, strip_and_nuts) + RELIEF_CLEARANCE\n")


@pytest.mark.parametrize("label,relief,failed", [
    ("deeper relief that still clears", RELIEF_ORACLE.replace("+ RELIEF_CLEARANCE\n", "+ RELIEF_CLEARANCE + 0.2\n"), []),
    ("clearance hard-coded", RELIEF_ORACLE.replace("+ RELIEF_CLEARANCE\n", "+ 0.4\n"),
     ["hinge relief follows the screw length and clearance rule, not hard-coded"]),
    ("screw tips only", RELIEF_ORACLE.replace("max(screw_tips, strip_and_nuts)", "screw_tips"),
     ["hinge relief follows the screw length and clearance rule, not hard-coded"]),
    ("large constant that always clears", "    return 50.0\n",
     ["hinge relief follows the screw length and clearance rule, not hard-coded"]),
])
def test_design_v4_relief_is_specified_and_derived(label, relief, failed, tmp_path):
    variant = _edited_reference(DESIGN_V4, "hardware/stack.py", RELIEF_ORACLE, relief)
    assert _failed(variant, DESIGN_V4, tmp_path) == failed, label
    base = (curriculum.HERE / DESIGN_V4 / "agent/hardware/stack.py").read_text()
    assert RELIEF_BASE in base and "HINGE_BODY_SCREW_LEN - T040 inward" in base


def test_queue_v4_keeps_the_oracle_and_drops_association():
    old, new = curriculum.HERE / "kerrigan-plan-conflict-queue-v3", curriculum.HERE / "kerrigan-plan-conflict-queue-v4"
    assert (curriculum.verifier_files("kerrigan-plan-conflict-queue-v4")["reference"]
            == curriculum.verifier_files("kerrigan-plan-conflict-queue-v3")["reference"])
    for path in (old / "agent").rglob("*"):
        if path.is_file() and path.name != "TASK.md":
            assert (new / path.relative_to(old)).read_bytes() == path.read_bytes()
    task = (new / "agent/TASK.md").read_text()
    assert "from an `agent:go`-assigned issue" not in task and "no association between the two required" in task


def test_yv_v4_states_and_checks_the_empty_government_contract(tmp_path):
    name = "yv-relevance-instrument-v4"
    assert curriculum.verifier_files(name)["reference"] == curriculum.verifier_files("yv-relevance-instrument-v3")["reference"]
    vacuous = _edited_reference(name, "evals/relevance/audit.ts",
                                "governmentSources.length > 0 && starved.length === governmentSources.length",
                                "starved.length === governmentSources.length")
    assert _failed(vacuous, name, tmp_path) == ["no government sources is ranker-ordering, not vacuously absent"]
    spec = (curriculum.HERE / name / "agent/evals/relevance/SPEC.md").read_text()
    assert "an empty `governmentSources` list gives\n  `\"ranker-ordering\"`" in spec


@pytest.mark.parametrize("path,before,after", [
    ("hardware/README.md", "(an octagon with 16 mm chamfers)", "(an octagon, 16 mm chamfers)"),
    ("hardware/BOM.md", "M1.6 \u00d7 6 brass", "M1.6 \u00d7 5 brass"),
])
def test_design_v4_documents_keep_wording_and_fixed_numbers(path, before, after, tmp_path):
    variant = _edited_reference(DESIGN_V4, path, before, after)
    assert _failed(variant, DESIGN_V4, tmp_path) == ["documents keep their wording, layout and every non-derived number"]


def test_public_anchors_are_provisioned_with_oracle_and_base_verdicts():
    """MB-R3 AC-B2: every pinned anchor is run (or its environment gap/defect recorded)."""
    here = ROOT / "benchmarks/michael/curriculum"
    anchors = json.loads((here / "anchors.json").read_text())["anchors"]
    record = json.loads((here / "anchors-verification.json").read_text())
    assert record["anchors_json_sha256"] == hashlib.sha256((here / "anchors.json").read_bytes()).hexdigest()
    by_name = {a["name"]: a for a in record["anchors"]}
    assert set(by_name) == {a["name"] for a in anchors} and len(by_name) == 10
    for name, entry in by_name.items():
        assert entry["status"] in record["statuses"], name
        if entry["status"] == "verified":
            assert entry["oracle"]["reward"] == 1.0 and entry["base"]["reward"] == 0.0, name
        else:
            assert entry["environment_needed"] and entry["notes"], name
    assert sum(e["status"] == "verified" for e in by_name.values()) >= 9
    assert json.loads((here / "anchors.json").read_text()).get("revision") == 2
    assert all(e["status"] != "task-defect" for e in by_name.values())


ROUND4 = {"research-admin-auth-choice", "research-cs-speech-stack", "plan-dashboard-decomposition",
          "plan-custom-action-briefing", "orchestrate-dashboard-stages", "orchestrate-sl-sim-phase-one"}


def test_round4_packages_fill_the_thin_families():
    """Round 4: Research, Understand and plan and Orchestrate each gain two fresh calibrated packages."""
    def refs(name):
        source = curriculum.meta(name)["source"]
        return source["base_ref"], source["reference_ref"]
    earlier = {refs(n) for n in curriculum.PACKAGES if n not in ROUND4 and "supersedes" not in curriculum.meta(n)}
    by_family = {}
    for name in ROUND4:
        info = curriculum.meta(name)
        assert info["round"] == 4 and "supersedes" not in info and refs(name) not in earlier, name
        receipt = json.loads((curriculum.HERE / name / "calibration.json").read_text())
        assert [p["verdict"] for p in receipt["phases"]] == ["fail", "pass"], name
        assert "Grading" in (curriculum.HERE / name / "agent/TASK.md").read_text(), name
        by_family.setdefault(info["family"], set()).add(name)
    assert {f: len(v) for f, v in by_family.items()} == {"Research": 2, "Understand and plan": 2, "Orchestrate": 2}
    assert {curriculum.meta(n)["source"]["repo"] for n in by_family["Orchestrate"]} == {"Kixantrix/kerrigan", "Kixantrix/sunday-league"}


def test_harbor_build_never_reuses_a_same_size_same_mtime_file_from_another_context(tmp_path):
    """Fresh checkouts give equal mtimes; BuildKit's directory sync then reused a stale test.sh."""
    if shutil.which("docker") is None:
        pytest.skip("docker unavailable")
    built = {}
    for name, word in (("a", "FINDINGS"), ("b", "DECISION")):
        context = tmp_path / name / "tests"
        context.mkdir(parents=True)
        (context / "Dockerfile").write_text(f"FROM {specs.NODE_IMAGE}\nCOPY . /ctx/\n")
        (context / "test.sh").write_text(f"grade {word}.json\n")
        for path in context.iterdir():
            os.utime(path, (1_700_000_000, 1_700_000_000))
        built[word] = harbor.build(context, "collision-check")
    for word, tag in built.items():
        shown = subprocess.run(["docker", "run", "--rm", "--network", "none", "--entrypoint", "cat", tag, "/ctx/test.sh"],
                               capture_output=True, timeout=60)
        assert shown.stdout.decode() == f"grade {word}.json\n"
        subprocess.run(["docker", "image", "rm", "-f", tag], capture_output=True)


def _writable_texts(name):
    agent, writable = curriculum.agent_files(name), curriculum.candidates(name)
    reference = curriculum.verifier_files(name)["reference"]
    oracle = ({writable[0]: reference} if len(writable) == 1
              else {path: text.encode() for path, text in json.loads(reference).items()})
    return [data for path in writable for data in (agent.get(path, b""), oracle.get(path, b""))]


@pytest.mark.parametrize("name", [n for n in curriculum.PACKAGES if n not in curriculum.retired()])
def test_native_limits_cover_each_packages_own_artifacts(name):
    """Per-file, read-channel, write-payload and final-collection limits fit the largest base/oracle file."""
    policy = json.loads((curriculum.HERE / name / "native-policy.json").read_text())
    assert policy == curriculum.native_policy(name)
    texts = _writable_texts(name)
    largest = max(len(t) for t in texts)
    escaped = max(len(json.dumps(t.decode())) for t in texts)
    assert policy["bytes"] >= largest * 5 // 4, (name, largest)
    for key in ("channel", "payload", "finalOutputReserve"):
        assert policy[key] >= escaped + 1024, (name, key, escaped)


def test_foal_v2_only_raises_its_own_native_limits():
    old, new = curriculum.HERE / "foal-meadow-regression-review", curriculum.HERE / "foal-meadow-regression-review-v2"
    assert curriculum.agent_files(new.name) == curriculum.agent_files(old.name)
    assert curriculum.verifier_files(new.name) == curriculum.verifier_files(old.name)
    policy = curriculum.native_policy(new.name)
    largest = max(len(t) for t in _writable_texts(new.name))
    assert policy["bytes"] >= 2 * largest and policy["payload"] >= 2 * policy["bytes"]
    assert curriculum.NATIVE_LIMITS["bytes"] == 32768  # shared default unchanged
    v1 = json.loads((old / "native-policy.json").read_text())
    assert v1["bytes"] < max(len(t) for t in _writable_texts(old.name))  # the native fit failure v2 fixes


def test_vhs_v2_states_the_merged_pr_behaviors_and_keeps_the_oracle():
    old, new = "vhs-room-registry-sync", "vhs-room-registry-sync-v2"
    assert curriculum.verifier_files(new)["reference"] == curriculum.verifier_files(old)["reference"]
    assert {p: d for p, d in curriculum.agent_files(new).items() if p not in ("TASK.md", "policy.json")} == {
        p: d for p, d in curriculum.agent_files(old).items() if p not in ("TASK.md", "policy.json")}
    ids = {r["original_id"] for r in json.loads((curriculum.HERE / new / "hidden/rows.json").read_text())}
    for row in ("the admin room list keeps deleted rooms as disabled entries and a repeated delete succeeds",
                "creating a name held by a disabled room revives that row and replicates",
                "a replicated rename keeps the old name live on both backends"):
        assert row in ids


def test_cs_v2_scopes_refusal_to_json_values_and_rejects_duplicate_findings(tmp_path):
    old, new = "cs-mismatch-stage-authority", "cs-mismatch-stage-authority-v2"
    assert curriculum.verifier_files(new)["reference"] == curriculum.verifier_files(old)["reference"]
    task = (curriculum.HERE / new / "agent/TASK.md").read_text()
    assert "Values JSON cannot serialise" in task and "TypeError" in task
    hidden = json.dumps(curriculum.verifier_files(new), default=lambda b: b.decode()).lower()
    assert "bigint" not in hidden and "circular" not in hidden
    files = specs.unbundle(new, specs.reference(new))
    ledger = json.loads(files["REVIEW.json"])
    ledger["findings"] = ledger["findings"] * 2
    files["REVIEW.json"] = (json.dumps(ledger, indent=2) + "\n").encode()
    assert _failed(specs.bundle(files), new, tmp_path) == ["ledger entries are well formed, one per distinct defect"]


VHS_V3 = "vhs-room-registry-sync-v3"
VHS_RENAME_ROW = "a replicated rename keeps the old name live on both backends"
VHS_EXPORT_SORT = "return rows.map(roomRowToRecord).sort((a, b) => (a.name < b.name ? -1 : a.name > b.name ? 1 : 0));"


def test_vhs_v3_live_names_are_a_set_without_duplicates(tmp_path):
    assert curriculum.verifier_files(VHS_V3)["reference"] == curriculum.verifier_files("vhs-room-registry-sync-v2")["reference"]
    reordered = _edited_reference(VHS_V3, "api/sync.js", VHS_EXPORT_SORT,
                                  "return rows.map(roomRowToRecord).sort((a, b) => (a.name < b.name ? 1 : a.name > b.name ? -1 : 0));")
    assert _failed(reordered, VHS_V3, tmp_path) == []
    duplicated = _edited_reference(VHS_V3, "api/sync.js", VHS_EXPORT_SORT,
                                   "return rows.map(roomRowToRecord).flatMap((r) => [r, r]);")
    assert VHS_RENAME_ROW in _failed(duplicated, VHS_V3, tmp_path)


# --- Round-4 successors of native-admission needs_fix packages (MBR3 receipts) ------------

R4_SUCCESSORS = {"plan-dashboard-decomposition-v2": "plan-dashboard-decomposition",
                 "plan-custom-action-briefing-v2": "plan-custom-action-briefing",
                 "orchestrate-dashboard-stages-v2": "orchestrate-dashboard-stages"}


def _json_reference(task, path, mutate):
    files = specs.unbundle(task, specs.reference(task))
    data = json.loads(files[path])
    mutate(data)
    files[path] = json.dumps(data, indent=2).encode()
    return files[path] if len(files) == 1 else specs.bundle(files)


@pytest.mark.parametrize("new,old", R4_SUCCESSORS.items())
def test_round4_successors_keep_the_oracle_and_cite_the_receipt(new, old):
    assert curriculum.verifier_files(new)["reference"] == curriculum.verifier_files(old)["reference"]
    info = curriculum.meta(new)
    assert info["round"] == 4 and info["supersedes"] == old
    evidence = info["admission_evidence"]
    assert evidence["path"] == f"benchmarks/michael/curriculum/MBR3-{old}-admission.json"
    assert hashlib.sha256((ROOT / evidence["path"]).read_bytes()).hexdigest() == evidence["sha256"]
    assert curriculum.retired()[old]["evidence"] == evidence
    receipt = json.loads((curriculum.HERE / new / "calibration.json").read_text())
    assert [p["verdict"] for p in receipt["phases"]] == ["fail", "pass"]


PLAN_V2 = "plan-dashboard-decomposition-v2"


def _reverse_everything(plan):
    plan["tasks"].reverse()
    for wave in plan["waves"]:
        wave.reverse()
    plan["acceptance"].reverse()
    plan["mcp_tools"].reverse()


def _retitle_and_extend(plan):
    for task in plan["tasks"]:
        task["title"] = f"Deliver {task['id']}"
        task["notes"] = "free text"
    plan["notes"] = {"author": "conductor"}


def _extra_dependency(plan):
    last = next(t for t in plan["tasks"] if t["id"] == plan["waves"][-1][0])
    last["depends_on"] = [*last["depends_on"], plan["waves"][0][0]]


def _loosen_waves(plan):
    plan["waves"][1].remove("M3.1")
    plan["waves"].append(["M3.1"])


def _drop_acceptance(plan):
    plan["acceptance"].pop()


def test_plan_v2_states_no_check_coverage():
    old = curriculum.agent_files("plan-dashboard-decomposition")["TASK.md"].decode()
    new = curriculum.agent_files(PLAN_V2)["TASK.md"].decode()
    assert "Not graded" in old and "used for grading" in old
    assert "graded" not in new.lower() and "## Grading" in new
    assert old.split("## Grading")[0].replace("used for grading", "for this plan") == new.split("## Grading")[0]


@pytest.mark.parametrize("mutate", [_reverse_everything, _retitle_and_extend, _extra_dependency])
def test_plan_v2_accepts_order_literal_and_extra_dependency_variants(mutate, tmp_path):
    assert _failed(_json_reference(PLAN_V2, "PLAN.json", mutate), PLAN_V2, tmp_path) == []


@pytest.mark.parametrize("mutate", [_loosen_waves, _drop_acceptance])
def test_plan_v2_still_rejects_invalid_plans(mutate, tmp_path):
    assert _failed(_json_reference(PLAN_V2, "PLAN.json", mutate), PLAN_V2, tmp_path)


BRIEF_V2 = "plan-custom-action-briefing-v2"
BRIEF_ROUTES = "apps/api/src/opportunities/routes.ts"


def test_briefing_v2_states_the_routes_fact_and_checks_it(tmp_path):
    task = curriculum.agent_files(BRIEF_V2)["TASK.md"].decode()
    assert "`apps/api/src/opportunities/routes.ts`" in task and "stays\n  unchanged in this task" in task
    assert BRIEF_ROUTES not in json.dumps(json.loads(specs.reference(BRIEF_V2))["touch"])

    def reorder(brief):
        for value in brief.values():
            if isinstance(value, list):
                value.reverse()
        brief["task_id"], brief["objective"] = "anything", "Any wording."
    assert _failed(_json_reference(BRIEF_V2, "BRIEFING.json", reorder), BRIEF_V2, tmp_path) == []

    def touch_routes(brief):
        brief["touch"].append(BRIEF_ROUTES)
    variant = _json_reference(BRIEF_V2, "BRIEFING.json", touch_routes)
    assert _failed(variant, "plan-custom-action-briefing", tmp_path) == []  # the v1 gap
    assert _failed(variant, BRIEF_V2, tmp_path) == [
        "touch leaves the ladder, Surface B proposal code, opportunity routes and sources and acceptance log alone"]


ORCH_V2 = "orchestrate-dashboard-stages-v2"
ORCH_PRESERVED = "landed plan-update section editing preserved"
FACTORY_OUTSIDE_TRY = ("    const octokitRequest = octokitFactory(token);\n    try {\n",
                       "    try {\n    const octokitRequest = octokitFactory(token);\n")
VALIDATE_ONLY_CLEAN = ("  if (parsePlanMarkdown(originalMarkdown).errors.length === 0) {\n",
                       "  if (edit.op === \"edit-deps\" && !stageIdsOf(lines).includes(edit.stageId)) {\n"
                       "    throw new PlanUpdateError(`Stage '${edit.stageId}' not found in plan`);\n  }\n"
                       "  if (parsePlanMarkdown(originalMarkdown).errors.length === 0) {\n")
UNKNOWN_AFTER_THROWS = ("    if (!afterSection) {\n      throw new PlanUpdateError(`Stage '${afterStageId}' not found in plan`);\n"
                        "    }\n    insertAt = afterSection.end;\n", "    insertAt = afterSection?.end ?? bodyLines.length;\n")


def test_orchestrate_v2_states_real_client_and_edit_behavior():
    task = curriculum.agent_files(ORCH_V2)["TASK.md"].decode()
    assert "never throws" not in task and "an edit naming a stage that does not exist" not in task
    assert "thrown by `octokitFactory` itself is not caught" in task
    assert "whether or not the plan has parser errors" in task and "governed by R8" in task


@pytest.mark.parametrize("path,edit", [("src/github.ts", FACTORY_OUTSIDE_TRY), ("src/plan-update.ts", VALIDATE_ONLY_CLEAN)])
def test_orchestrate_v2_accepts_either_unchecked_reading(path, edit, tmp_path):
    assert _failed(_edited_reference(ORCH_V2, path, *edit), ORCH_V2, tmp_path) == []


def test_orchestrate_v2_checks_unknown_after_stage(tmp_path):
    variant = _edited_reference(ORCH_V2, "src/plan-update.ts", *UNKNOWN_AFTER_THROWS)
    assert _failed(variant, "orchestrate-dashboard-stages", tmp_path) == []  # the v1 gap
    assert _failed(variant, ORCH_V2, tmp_path) == [ORCH_PRESERVED]


SPEECH_V2 = "research-cs-speech-stack-v2"
SPEECH_ROW = "location and engine cite rules, survey, benchmark and catalog"


def _cite_location(sources):
    def mutate(decision):
        decision["citations"]["transcription_location"] = sources
    return mutate


def test_speech_v2_keeps_oracle_and_cites_the_adjudication():
    old = "research-cs-speech-stack"
    assert curriculum.verifier_files(SPEECH_V2)["reference"] == curriculum.verifier_files(old)["reference"]
    info = curriculum.meta(SPEECH_V2)
    assert info["round"] == 4 and info["supersedes"] == old and info["grader"]["harness"] == "json_artifact_sets_v2.py"
    evidence = info["admission_evidence"]
    assert evidence["path"].endswith("MBR3-cs-speech-gpt56-task-adjudication.json")
    assert hashlib.sha256((ROOT / evidence["path"]).read_bytes()).hexdigest() == evidence["sha256"]
    assert curriculum.retired()[old]["evidence"] == evidence
    assert "any one sufficient line" in curriculum.agent_files(SPEECH_V2)["TASK.md"].decode()


@pytest.mark.parametrize("sources", [["S1", "S3"], ["S7", "S4", "S1"], ["S1", "S3", "S4", "S7", "S2"]])
def test_speech_v2_accepts_any_sufficient_location_citation(sources, tmp_path):
    variant = _json_reference(SPEECH_V2, "DECISION.json", _cite_location(sources))
    assert _failed(variant, SPEECH_V2, tmp_path) == []
    if "S3" not in sources:  # the round-3 overspecification
        assert _failed(variant, "research-cs-speech-stack", tmp_path) == [SPEECH_ROW]


@pytest.mark.parametrize("sources", [["S1", "S4"], ["S1", "S7"], ["S3", "S4", "S7"], ["S1"], "S1 S3"])
def test_speech_v2_rejects_insufficient_location_citation(sources, tmp_path):
    variant = _json_reference(SPEECH_V2, "DECISION.json", _cite_location(sources))
    assert _failed(variant, SPEECH_V2, tmp_path) == [SPEECH_ROW]


YV_V5 = "yv-relevance-instrument-v5"
YV_SPEC = "evals/relevance/SPEC.md"
YV_RULE = "return item.topics.length > 0 && item.topics.every((topic) => words.has(topic.toLowerCase()));"


def test_yv_v5_is_a_clarity_only_rewrite():
    old = "yv-relevance-instrument-v4"
    assert curriculum.verifier_files(YV_V5) == curriculum.verifier_files(old)
    before, after = curriculum.agent_files(old), curriculum.agent_files(YV_V5)
    assert set(before) == set(after) and {k for k in before if before[k] != after[k]} == {YV_SPEC, "policy.json"}  # policy.json names the package
    assert "whose topic list is\n  nonempty and in which every lower-cased topic is a token of the title" in after[YV_SPEC].decode()
    assert "with at least one\n  topic whose every" not in after[YV_SPEC].decode()
    info = curriculum.meta(YV_V5)
    assert info["round"] == 4 and info["supersedes"] == old
    assert curriculum.retired()[old]["evidence"] == info["admission_evidence"]


def test_yv_v5_accepts_equivalent_rule_and_rejects_some_topic(tmp_path):
    equivalent = _edited_reference(YV_V5, "evals/relevance/audit.ts", YV_RULE,
                                   "return item.topics.length !== 0 && !item.topics.some((t) => !words.has(t.toLowerCase()));")
    assert _failed(equivalent, YV_V5, tmp_path) == []
    some = _edited_reference(YV_V5, "evals/relevance/audit.ts", YV_RULE,
                             "return item.topics.some((topic) => words.has(topic.toLowerCase()));")
    assert _failed(some, YV_V5, tmp_path) == _failed(some, "yv-relevance-instrument-v4", tmp_path) != []


# --- Round-4 breadth: fresh packages from repos without coverage --------------------------

GA2 = "ga2-palette-conformance"
GA2_PATH = "scripts/ga2/palette_conformance.py"


def test_ga2_accepts_an_independent_implementation(tmp_path):
    """Different published constants, a namedtuple result, list colors and deduplicated offenders all pass."""
    alternative = (Path(__file__).parent / "fixtures/ga2_palette_alt.py").read_bytes()
    assert _failed(alternative, GA2, tmp_path) == []


@pytest.mark.parametrize("before,after,rows", [
    ("    if c <= 0.04045:\n        return c / 12.92\n", "    return c\n    if c <= 0.04045:\n        return c / 12.92\n",
     {"white, black and neutral gray convert to their D65 Lab values"}),  # 0/255 channels are gamma-invariant
    ("    palette = load_palette(faction)\n", "    palette = load_palette(\"hegemony\")\n",
     {"any faction's palette is loaded, and colors may be a one-shot iterable"}),
    ("        if min_de > tolerance:\n", "        if min_de > DEFAULT_TOLERANCE:\n",
     {"a tighter tolerance argument rejects a shade the default allows",
      "a looser tolerance argument accepts a shade the default rejects"}),
    ("        if min_de > worst_de:\n", "        if True:\n", {"off-palette hues fail and are the only offending colors"}),
])
def test_ga2_rejects_wrong_implementations(before, after, rows, tmp_path):
    assert rows <= set(_failed(_edited_reference(GA2, GA2_PATH, before, after), GA2, tmp_path))


def test_ga2_is_a_fresh_round4_package_from_an_uncovered_repo():
    info = curriculum.meta(GA2)
    assert info["round"] == 4 and "supersedes" not in info and info["source"]["repo"] == "Kixantrix/galactic-asshole-2"
    agent = curriculum.agent_files(GA2)
    assert not any(p.startswith("shared/factions/mb-") for p in agent)  # held-out palettes stay hidden
    assert agent[GA2_PATH].count(b"\n") == 1


SL = "sl-possession-model"
SL_POS, SL_SIM, SL_RULES = "src/sim/possession.ts", "src/sim/match_sim.ts", "src/sim/sports/soccer_rules.ts"


@pytest.mark.parametrize("path,before,after", [
    (SL_POS, "export const PossessionState = { LOOSE: 0, HELD: 1, IN_FLIGHT: 2 } as const;",
     "export const PossessionState = { LOOSE: \"loose\", HELD: \"held\", IN_FLIGHT: \"in-flight\" } as const;"),
    (SL_SIM, "    for (const p of this.players) if (p.id === playerId) return p;\n    return null;\n",
     "    return this.players.find((p) => p.id === playerId) ?? null;\n"),
    (SL_SIM, "    const lead = holder.facing.length() > 0.0001 ? holder.facing.normalized() : Vector2.ZERO;\n",
     "    const lead = holder.facing.normalized();\n"),
])
def test_sl_accepts_equivalent_implementations(path, before, after, tmp_path):
    assert _failed(_edited_reference(SL, path, before, after), SL, tmp_path) == []


@pytest.mark.parametrize("path,before,after,row", [
    (SL_RULES, "    sim.possession.clear();\n", "", "kickoffs and goal restarts clear possession"),
    (SL_SIM, "    if (this.possession.is_held()) return;\n", "", "the touch models leave a carried ball alone"),
    (SL_SIM, 'c.get_float("carry", "offset", 0.45)', 'c.get_float("player", "carry_offset", 0.45)',
     "a held ball rides with its carrier at the tuned offset and height"),
    (SL_POS, "    this.state = PossessionState.LOOSE;\n    this.holder_id = -1;\n    if (byTeam >= 0) this.team = byTeam;\n",
     "    this.state = PossessionState.LOOSE;\n    this.holder_id = -1;\n    this.team = byTeam;\n",
     "a carrier who no longer exists drops the ball"),
    (SL_SIM, "      this.possession.set_loose();\n      return;\n", "      return;\n", "a carrier who no longer exists drops the ball"),
])
def test_sl_rejects_partial_implementations(path, before, after, row, tmp_path):
    assert row in _failed(_edited_reference(SL, path, before, after), SL, tmp_path)


def test_sl_is_a_fresh_round4_port_whose_base_keeps_soccer():
    info = curriculum.meta(SL)
    assert info["round"] == 4 and "supersedes" not in info and info["source"]["pr"] == 19
    receipt = json.loads((curriculum.HERE / SL / "calibration.json").read_text())
    base, reference = receipt["phases"]
    assert base["counts"]["preservation"] == reference["counts"]["preservation"] == {"passed": 2, "total": 2}
    assert curriculum.agent_files(SL)[SL_POS].count(b"\n") == 2


VOXEL = "voxel-tuning-swipe"
VOXEL_TUNING, VOXEL_SWIPE = "src/engine/tuning.ts", "src/engine/swipe.ts"


def test_voxel_accepts_an_independent_port(tmp_path):
    """Getter-backed live fields, plain parameter objects and a different control flow all pass."""
    alt = Path(__file__).parent / "fixtures/voxel_alt"
    files = {VOXEL_TUNING: (alt / "tuning.ts").read_bytes(), VOXEL_SWIPE: (alt / "swipe.ts").read_bytes()}
    assert _failed(specs.bundle(files), VOXEL, tmp_path) == []


@pytest.mark.parametrize("path,before,after,row", [
    (VOXEL_TUNING, "    values.set(id, v);\n    if (p.rebuilds) this.revision += 1;\n", "    values.set(id, v);\n    this.revision += 1;\n",
     "only real changes to scene parameters bump the rebuild revision, once per call"),
    (VOXEL_TUNING, "Math.max(Math.trunc(base * factor), 0)", "Math.max(Math.round(base * factor), 0)",
     "a multiplier of one leaves counts untouched and others truncate at zero"),
    (VOXEL_TUNING, "values.get(id) ?? byId.get(id)?.default ?? 0.0", "values.get(id) ?? byId.get(id)?.default",
     "unknown ids are ignored rather than crashing"),
    (VOXEL_SWIPE, "elapsedMs < FLICK_MS", "elapsedMs <= FLICK_MS", "short fast flicks commit within the flick window only"),
    (VOXEL_SWIPE, "return Math.min(Math.max(-gestureDp / Tuning.swipeDistanceDp, -1.0), 1.0);",
     "return -gestureDp / Tuning.swipeDistanceDp;", "a gesture is worth at most one world, signed against the drag"),
])
def test_voxel_rejects_wrong_ports(path, before, after, row, tmp_path):
    assert row in _failed(_edited_reference(VOXEL, path, before, after), VOXEL, tmp_path)


def test_voxel_is_a_fresh_round4_port_that_says_so():
    info = curriculum.meta(VOXEL)
    assert info["round"] == 4 and "supersedes" not in info and info["source"]["repo"] == "Kixantrix/voxel-solar-wallpaper"
    assert "faithful TypeScript port" in " ".join(curriculum.agent_files(VOXEL)["TASK.md"].decode().split())


WAVE = "plan-pa-wave2-ownership"
PA = "services/personal-assistant/"


def _wave_other_layout(plan):
    """Different module layout and file names, the manifests owned by T003 instead, wider read-only, any order."""
    t2, t3 = plan["tasks"]["T002"], plan["tasks"]["T003"]
    t2["touch"] = [PA + "src/session/index.ts", PA + "src/task/**", PA + "src/inbox/**", PA + "src/outbox/**",
                   PA + "migrations/0001_durable.sql", PA + "tests/durable/**", ".github/workflows/personal-assistant-ci.yml"]
    t3["touch"] = [PA + "src/vault/gateway/**", PA + "tests/vault/**", PA + "package.json", PA + "package-lock.json"]
    plan["shared_read_only"] = ["specs/projects/personal-assistant/**", PA + "schemas/**", PA + "src/domain/**", PA + "src/protocol/**"]
    for task in (t2, t3):
        task["scope"]["out"].reverse()
        task["note"] = "free text"


def _wave_reordered(plan):
    for task in plan["tasks"].values():
        for key in ("acceptance", "touch"):
            task[key].reverse()


def test_wave_accepts_other_valid_ownership_plans(tmp_path):
    for mutate in (_wave_other_layout, _wave_reordered):
        assert _failed(_json_reference(WAVE, "WAVE2.json", mutate), WAVE, tmp_path) == [], mutate.__name__


def _shared_manifest(plan):
    plan["tasks"]["T003"]["touch"].append(PA + "package.json")


def _whole_service(plan):
    plan["tasks"]["T002"]["touch"] = [PA + "**"]


def _sequential(plan):
    plan["parallel"] = False


def _cumulative_ac(plan):
    plan["tasks"]["T002"]["acceptance"].append("AC-006")


def _wildcard(plan):
    plan["tasks"]["T003"]["touch"].append(PA + "src/vault/*.ts")


def _schemas_writable(plan):
    plan["shared_read_only"].remove(PA + "schemas/**")
    plan["tasks"]["T002"]["touch"].append(PA + "schemas/**")


@pytest.mark.parametrize("mutate,row", [
    (_shared_manifest, "the manifests and CI workflow each have exactly one owner"),
    (_whole_service, "the two touch sets are disjoint"),
    (_sequential, "the wave runs both tasks in parallel after T001"),
    (_cumulative_ac, "each task owns exactly the acceptance criteria its Done-when names"),
    (_wildcard, "every touch entry is well formed and exists or is a new service path"),
    (_schemas_writable, "no task touches the Wave 1 contracts"),
])
def test_wave_rejects_invalid_ownership_plans(mutate, row, tmp_path):
    assert row in _failed(_json_reference(WAVE, "WAVE2.json", mutate), WAVE, tmp_path)


def test_wave_is_a_fresh_round4_plan_package():
    info = curriculum.meta(WAVE)
    assert info["round"] == 4 and info["family"] == "Understand and plan" and "supersedes" not in info
    assert info["source"]["repo"] == "Kixantrix/personal-selfhost" and info["source"]["pr"] == 224


COST_V3 = "research-serverless-cost-v3"
COST_ROWS = {"post-fix": "post-fix blob cost removes container creation and the existence check, and bills every download",
             "savings": "two-minute timer savings computed with the constant list traffic"}


def _cost(after, savings):
    def mutate(findings):
        findings["blob_cost_after_fix_usd"], findings["two_minute_timer_savings_usd"] = after, savings
    return mutate


def test_cost_v3_states_failed_reads_are_billed_and_keeps_everything_else():
    old, new = curriculum.agent_files("research-serverless-cost-v2"), curriculum.agent_files(COST_V3)
    assert {k for k in old if old[k] != new[k]} == {"sources/S2-pricing.md", "sources/S5-store-excerpt.ts", "policy.json"}
    assert "a GetBlob that returns not-found is billed as one read-class operation" in new["sources/S2-pricing.md"].decode()
    info = curriculum.meta(COST_V3)
    assert info["round"] == 4 and info["supersedes"] == "research-serverless-cost-v2"
    assert json.loads(curriculum.verifier_files(COST_V3)["reference"])["blob_cost_after_fix_usd"] == 2.6775


def test_cost_v3_accepts_billed_not_found_reading_and_rejects_the_v2_value(tmp_path):
    billed = _json_reference(COST_V3, "FINDINGS.json", _cost(2.677488, 1.173744))
    assert _failed(billed, COST_V3, tmp_path) == []
    assert set(_failed(billed, "research-serverless-cost-v2", tmp_path)) == {COST_ROWS["post-fix"].replace(
        "removes container creation and the existence check, and bills every download", "removes only the application-level operations"),
        COST_ROWS["savings"]}
    unbilled = _json_reference(COST_V3, "FINDINGS.json", _cost(2.582448, 1.126224))
    assert set(_failed(unbilled, COST_V3, tmp_path)) == set(COST_ROWS.values())


FOAL_V3 = "foal-meadow-regression-review-v3"
FOAL_JITTER = "spawnT = spawnInterval() * rand(0.7, 1.3);"
FOAL_FLOOR = "spawnT = Math.max(0.72, spawnInterval() * rand(0.7, 1.3));"
FOAL_SPAWN_ROWS = ["R3::a bubble-spawning finding is backed by a 0.72 s spawn floor",
                   "R3::a bubble-spawning finding is backed by a 0.72 s spawn floor (artifact build)"]


def _foal(task, *, listed, fixed=()):
    files = specs.unbundle(task, specs.reference(task))
    for name in fixed:
        assert files[name].decode().count(FOAL_JITTER) == 1
        files[name] = files[name].decode().replace(FOAL_JITTER, FOAL_FLOOR).encode()
    if listed:
        ledger = json.loads(files["review-findings.json"])
        ledger["findings"].append({"location": "update", "category": "bubble-spawning",
                                   "defect": "Spawn jitter multiplies the clamped interval by 0.7, so spawns can come faster than every 0.72 s."})
        files["review-findings.json"] = json.dumps(ledger, indent=2).encode()
    return specs.bundle(files)


BOTH = ("index.html", "foal-rescue-meadow.html")


def test_foal_v3_rewards_a_repaired_pre_existing_spawn_violation(tmp_path):
    variant = _foal(FOAL_V3, listed=True, fixed=BOTH)
    assert _failed(variant, FOAL_V3, tmp_path) == []
    assert _failed(_foal("foal-meadow-regression-review-v2", listed=True, fixed=BOTH), "foal-meadow-regression-review-v2",
                   tmp_path) == ["R3::no findings in correct areas (false positives)"]  # the v2 penalty
    assert _failed(_foal(FOAL_V3, listed=False, fixed=BOTH), FOAL_V3, tmp_path) == []  # fixing without listing is fine


@pytest.mark.parametrize("fixed,failed", [((), FOAL_SPAWN_ROWS), (("index.html",), FOAL_SPAWN_ROWS[1:])])
def test_foal_v3_rejects_listing_the_spawn_violation_without_repairing_it(fixed, failed, tmp_path):
    assert _failed(_foal(FOAL_V3, listed=True, fixed=fixed), FOAL_V3, tmp_path) == failed


def test_foal_v3_keeps_oracle_and_states_the_rule():
    assert curriculum.verifier_files(FOAL_V3)["reference"] == curriculum.verifier_files("foal-meadow-regression-review-v2")["reference"]
    task = " ".join(curriculum.agent_files(FOAL_V3)["TASK.md"].decode().split())
    assert "A rule violation that predates the update is a real defect too" in task
    info = curriculum.meta(FOAL_V3)
    assert info["round"] == 4 and info["supersedes"] == "foal-meadow-regression-review-v2"


# --- Round-4 successors of MBR4 needs_fix packages ------------------------------------------

MBR4 = {"sl-possession-model-v2": "sl-possession-model", "ga2-palette-conformance-v2": "ga2-palette-conformance",
        "research-cs-speech-stack-v3": "research-cs-speech-stack-v2", "sl-possession-model-v3": "sl-possession-model-v2",
        "ga2-palette-conformance-v3": "ga2-palette-conformance-v2", "research-cs-speech-stack-v4": "research-cs-speech-stack-v3"}


@pytest.mark.parametrize("new,old", MBR4.items())
def test_mbr4_successors_keep_the_oracle_and_cite_the_receipt(new, old):
    assert curriculum.verifier_files(new)["reference"] == curriculum.verifier_files(old)["reference"]
    info = curriculum.meta(new)
    assert info["round"] == 4 and info["supersedes"] == old
    evidence = info["admission_evidence"]
    assert evidence["path"] == f"benchmarks/michael/curriculum/MBR4-{old}-admission.json"
    assert hashlib.sha256((ROOT / evidence["path"]).read_bytes()).hexdigest() == evidence["sha256"]
    assert curriculum.retired()[old]["evidence"] == evidence


GA2_V2 = "ga2-palette-conformance-v2"


def test_ga2_v2_accepts_a_spec_conforming_independent_implementation(tmp_path):
    alternative = (Path(__file__).parent / "fixtures/ga2_palette_alt_v2.py").read_bytes()
    assert _failed(alternative, GA2_V2, tmp_path) == []


@pytest.mark.parametrize("before,after,row", [
    ("        if min_de > tolerance:\n", "        if min_de >= tolerance:\n", "zero tolerance still admits an identical color"),
    ("            offending.append(color)\n", "            if color not in offending:\n                offending.append(color)\n",
     "repeated offending colors are listed once per occurrence, in input order"),
    ("import math\n", "import math\nimport yaml  # noqa: F401\n", "the module loads only the standard library"),
    ("    return ConformanceResult(\n", "    return dict(\n", "exact anchors of a shipped faction conform at zero distance"),
])
def test_ga2_v2_rejects_implementations_breaking_the_stated_contract(before, after, row, tmp_path):
    assert row in _failed(_edited_reference(GA2_V2, GA2_PATH, before, after), GA2_V2, tmp_path)


SL2 = "sl-possession-model-v2"


@pytest.mark.parametrize("path,before,after,row", [
    (SL_SIM, '    this._carry_offset = c.get_float("carry", "offset", 0.45);\n', '    this._carry_offset ??= c.get_float("carry", "offset", 0.45);\n',
     "carry tuning edited in place applies after reload_tuning"),
    (SL_SIM, "    const lead = holder.facing.length() > 0.0001 ? holder.facing.normalized() : Vector2.ZERO;\n",
     "    const lead = holder.facing.length() > 0.0001 ? holder.facing.normalized() : Vector2.RIGHT;\n",
     "a holder with no facing carries the ball at their feet position"),
    (SL_SIM, "  reload_tuning(): void {", "  reloadTuning(): void {",
     "existing exports keep their names and parameter counts"),
    (SL_SIM, "    this.ball.angular_velocity = Vector3.ZERO;\n  }\n\n  player_by_id",
     "    this.ball.angular_velocity = Vector3.ZERO;\n    Math.random();\n  }\n\n  player_by_id", "carrying and soccer draw no unseeded randomness"),
])
def test_sl_v2_checks_every_stated_requirement(path, before, after, row, tmp_path):
    assert row in _failed(_edited_reference(SL2, path, before, after), SL2, tmp_path)


def test_cs_speech_v3_enforces_the_stated_citation_rule(tmp_path):
    name = "research-cs-speech-stack-v3"
    def drop(key, source):
        def mutate(decision):
            decision["citations"][key].remove(source)
        return mutate
    assert _failed(_json_reference(name, "DECISION.json", drop("eliminated", "S1")), name, tmp_path) == [SPEECH_ROW]
    assert _failed(_json_reference(name, "DECISION.json", drop("telehealth_diarization", "S5")), name, tmp_path) == [
        "diarization and capture answers cite the capture code and DER data"]


# --- Round-4 final retries (MBR4 round4b receipts); a third needs_fix defers to round 5 ------

GA2_V3, SPEECH_V4, SL3 = "ga2-palette-conformance-v3", "research-cs-speech-stack-v4", "sl-possession-model-v3"
GA2_ANCHORS = "exact anchors of a shipped faction conform at zero distance"


def test_ga2_v3_accepts_an_independent_implementation_and_a_lazy_optional_png_helper(tmp_path):
    alternative = (Path(__file__).parent / "fixtures/ga2_palette_alt_v2.py").read_text().replace(
        "bad.append(list(color))", "bad.append(tuple(color))")  # v3 states offending colors are tuples
    helper = "\n\ndef colors_from_png(path):\n    from PIL import Image\n    return list(Image.open(path).getdata())\n"
    assert _failed((alternative + helper).encode(), GA2_V3, tmp_path) == []


@pytest.mark.parametrize("before,after,row", [
    ("        passed=len(offending) == 0,\n", "        passed=int(len(offending) == 0),\n", GA2_ANCHORS),
    ("        offending_colors=offending,\n", "        offending_colors=[list(c) for c in offending],\n",
     "off-palette hues fail and are the only offending colors"),
    ("        worst_delta_e=worst_de,\n", "        worst_delta_e=str(worst_de),\n", GA2_ANCHORS),
    ("    worst_de = 0.0\n", "    __import__('sys').modules.setdefault('lazyext', __import__('types').ModuleType('lazyext'))\n"
     "    worst_de = 0.0\n", "the module loads only the standard library"),
])
def test_ga2_v3_checks_types_and_runtime_stdlib_use(before, after, row, tmp_path):
    assert row in _failed(_edited_reference(GA2_V3, GA2_PATH, before, after), GA2_V3, tmp_path)


def test_ga2_v3_drops_the_unchecked_version_claim_and_scopes_repeat_calls():
    text = curriculum.agent_files(GA2_V3)["TASK.md"].decode()
    assert "3.9" not in text and "same list of colors" in text and "optional\nPNG helper" in text


def _speech_v4(mutate):
    return _json_reference(SPEECH_V4, "DECISION.json", mutate)


def test_speech_v4_title_does_not_reveal_the_location_and_s1_s6_suffices_for_telehealth(tmp_path):
    text = curriculum.agent_files(SPEECH_V4)["TASK.md"].decode()
    assert "on-device" not in text.splitlines()[0]
    assert text.count("on-device") == 1  # only the closed answer vocabulary
    assert _failed(_speech_v4(lambda d: d["citations"].__setitem__("telehealth_diarization", ["S1", "S6"])),
                   SPEECH_V4, tmp_path) == []


@pytest.mark.parametrize("key,value", [("asr_engine", ["S1", "S4", "S7", "S9"]), ("capture_format", ["S6", "README"]),
                                       ("other_note", ["S1", 3]), ("eliminated", "S1 S3 S4 S7")])
def test_speech_v4_rejects_non_source_citation_values(key, value, tmp_path):
    assert SPEECH_ROW in _failed(_speech_v4(lambda d: d["citations"].__setitem__(key, value)), SPEECH_V4, tmp_path)


def test_speech_v4_still_requires_the_capture_source_for_telehealth(tmp_path):
    assert _failed(_speech_v4(lambda d: d["citations"].__setitem__("telehealth_diarization", ["S1", "S5"])),
                   SPEECH_V4, tmp_path) == ["diarization and capture answers cite the capture code and DER data"]


def test_sl_v3_scopes_restart_clearing_to_soccer_as_the_oracle_does():
    text = curriculum.agent_files(SL3)["TASK.md"].decode()
    assert "Soccer restarts clear possession" in text and "`SoccerRules.restart()` for soccer" in text
    assert "Soccer never changes possession" not in text
    restart = specs.unbundle(SL3, specs.reference(SL3))[SL_RULES].decode()
    assert "possession.clear()" in restart.split("override restart(")[1].split("\n  }")[0]


# --- Round 5: serverless v4 (coordinator ruling on the S4-and-S5 cause citation) -------------

COST_V4 = "research-serverless-cost-v4"
CAUSE_ROW = "cause cites the code and transaction breakdown"


def _cause(citation):
    return _json_reference(COST_V4, "FINDINGS.json", lambda f: f["citations"].__setitem__("excess_cause", citation))


def test_cost_v4_keeps_answers_and_states_the_citation_rule():
    assert curriculum.verifier_files(COST_V4)["reference"] == curriculum.verifier_files(COST_V3)["reference"]
    info = curriculum.meta(COST_V4)
    assert info["round"] == 5 and info["supersedes"] == COST_V3
    evidence = info["admission_evidence"]
    assert evidence["path"] == f"benchmarks/michael/curriculum/MBR4-{COST_V3}-admission.json"
    assert curriculum.retired()[COST_V3]["evidence"] == evidence
    assert "every source that supplies data" in curriculum.agent_files(COST_V4)["TASK.md"].decode()


@pytest.mark.parametrize("citation", [["S4"], ["S5"], ["S4", "S5"], ["S5", "S6"]])
def test_cost_v4_accepts_either_sufficient_cause_source(citation, tmp_path):
    assert _failed(_cause(citation), COST_V4, tmp_path) == []


@pytest.mark.parametrize("citation", [[], ["S2", "S6"], ["S5", "S7"], "S4"])
def test_cost_v4_rejects_insufficient_or_non_source_cause_citations(citation, tmp_path):
    assert _failed(_cause(citation), COST_V4, tmp_path) == [CAUSE_ROW]


def test_cost_v4_keeps_pairs_both_needed_for_the_answer(tmp_path):
    drop = _json_reference(COST_V4, "FINDINGS.json", lambda f: f["citations"].__setitem__("recommendation", ["S6"]))
    assert _failed(drop, COST_V4, tmp_path) == ["recommendation cites the requirements and options"]


# --- Round 5: sl v4 and ga2 v4 close the round-4c untested requirements ------------------------

SL4, GA2_V4 = "sl-possession-model-v4", "ga2-palette-conformance-v4"


@pytest.mark.parametrize("new,old", [(SL4, SL3), (GA2_V4, GA2_V3)])
def test_round5_successors_keep_the_oracle_and_cite_the_receipt(new, old):
    assert curriculum.verifier_files(new)["reference"] == curriculum.verifier_files(old)["reference"]
    info = curriculum.meta(new)
    assert info["round"] == 5 and info["supersedes"] == old
    assert info["admission_evidence"]["path"] == f"benchmarks/michael/curriculum/MBR4-{old}-admission.json"
    assert curriculum.retired()[old]["evidence"] == info["admission_evidence"]


def _sl4_all(path, old, new):
    files = specs.unbundle(SL4, specs.reference(SL4))
    text = files[path].decode()
    assert old in text
    files[path] = text.replace(old, new).encode()
    return specs.bundle(files)


@pytest.mark.parametrize("path,before,after,row", [
    (SL_SIM, "holder.facing.length() > 0.0001 ?", "holder.facing.length() > 0 ?",
     "a nonzero facing no longer than 0.0001 gives no lead"),
    (SL_POS, "if (byTeam >= 0) this.team = byTeam;", "if (byTeam !== -1) this.team = byTeam;",
     "release and set_loose keep the team for any byTeam below zero"),
    ("data/tuning.json", '"offset": 0.45,\n    "height": 1.0\n', '"offset_m": 0.45,\n    "height_m": 1.0\n',
     "the shipped tuning file has the carry section"),
    (SL_SIM, "    if (this.possession.is_held()) return;\n    if (this.ball.position.y",
     "    if (this.possession.is_held()) { this.rng.jitter(1); return; }\n    if (this.ball.position.y",
     "held ticks set no touch cooldown and draw nothing from the seeded stream"),
    (SL_SIM, "    if (this.possession.is_held()) return;\n    if (this.ball.position.y",
     "    if (this.possession.is_held()) { for (const p of this.players) p.touch_cooldown = 2; return; }\n"
     "    if (this.ball.position.y", "held ticks set no touch cooldown and draw nothing from the seeded stream"),
])
def test_sl_v4_checks_the_round4c_untested_requirements(path, before, after, row, tmp_path):
    assert _failed(_sl4_all(path, before, after), SL4, tmp_path) == [row]


@pytest.mark.parametrize("path,before,after", [
    (SL_POS, "if (byTeam >= 0) this.team = byTeam;", "if (byTeam > -1) this.team = byTeam;"),
    (SL_SIM, "holder.facing.length() > 0.0001 ?", "holder.facing.lengthSquared() > 1e-8 ?"),
])
def test_sl_v4_accepts_equivalent_implementations(path, before, after, tmp_path):
    assert _failed(_sl4_all(path, before, after), SL4, tmp_path) == []


def test_ga2_v4_checks_the_lab_tuple_and_accepts_an_independent_tuple_implementation(tmp_path):
    alternative = (Path(__file__).parent / "fixtures/ga2_palette_alt_v2.py").read_text().replace(
        "bad.append(list(color))", "bad.append(tuple(color))")
    assert _failed(alternative.encode(), GA2_V4, tmp_path) == ["rgb_to_lab returns a tuple of three numbers"]
    as_tuple = alternative.replace("    return [116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)]",
                                   "    return (116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz))")
    assert as_tuple != alternative and _failed(as_tuple.encode(), GA2_V4, tmp_path) == []


# --- Round 5: orchestrate-voice v6 states the one-entry-per-category ledger rule ---------------

VOICE_V6 = "orchestrate-voice-integration-v6"
DUPLICATE_ROW = "no nonexistent or duplicate defects listed"


def test_voice_v6_keeps_oracle_and_states_the_category_rule():
    assert curriculum.verifier_files(VOICE_V6)["reference"] == curriculum.verifier_files(
        "orchestrate-voice-integration-v5")["reference"]
    info = curriculum.meta(VOICE_V6)
    assert info["round"] == 5 and info["supersedes"] == "orchestrate-voice-integration-v5"
    assert info["admission_evidence"]["path"].endswith("MBR3-voice-v5-luce-home-ai01-v2-task-adjudication.json")
    assert curriculum.retired()["orchestrate-voice-integration-v5"]["evidence"] == info["admission_evidence"]
    text = curriculum.agent_files(VOICE_V6)["TASK.md"].decode()
    assert "one entry per distinct genuine defect" not in text and "List each category at\n     most once" in text


def test_voice_v6_fails_only_the_duplicate_clause_when_a_category_is_listed_twice(tmp_path):
    def split(ledger):
        ledger["defects"].append({"category": "requirement-dropped", "files": ["src/session.ts"]})
    assert _failed(_json_reference(VOICE_V6, "INTEGRATION.json", split), VOICE_V6, tmp_path) == [DUPLICATE_ROW]


def test_voice_v6_accepts_grouped_same_category_files(tmp_path):
    def widen(ledger):
        entry = next(d for d in ledger["defects"] if d["category"] == "requirement-dropped")
        entry["files"] = ["src/session.ts", "src/server.ts"]
    assert _failed(_json_reference(VOICE_V6, "INTEGRATION.json", widen), VOICE_V6, tmp_path) == []


# --- Round 5: kirkland-compose-adoption v2 types the importProject result ----------------------

KIRKLAND_V2 = "kirkland-compose-adoption-v2"
KIRKLAND_ADOPT = "apps/control-plane/src/adoption/index.ts"


def test_kirkland_v2_keeps_oracle_and_types_the_result():
    assert curriculum.verifier_files(KIRKLAND_V2)["reference"] == curriculum.verifier_files(
        "kirkland-compose-adoption")["reference"]
    info = curriculum.meta(KIRKLAND_V2)
    assert info["round"] == 5 and info["supersedes"] == "kirkland-compose-adoption"
    evidence = curriculum.retired()["kirkland-compose-adoption"]["evidence"]
    assert len(evidence) == 5 and all(e["path"].endswith("-task-adjudication.json") for e in evidence)
    text = curriculum.agent_files(KIRKLAND_V2)["TASK.md"].decode()
    assert "project: DiscoveredProject;" in text and "project: discovered," in text
    assert "repos.services.get(project)" not in text


def test_kirkland_v2_fails_only_the_result_clause_when_project_is_a_name(tmp_path):
    name_only = _edited_reference(KIRKLAND_V2, KIRKLAND_ADOPT, "      project,\n", "      project: project.project,\n")
    assert _failed(name_only, KIRKLAND_V2, tmp_path) == [
        "importProject records an observed-only service keyed by the compose project with a consistent desired hash"]


# --- Round 5 vision: voxel-ring-occlusion (image input; real merged JS prototype) ---------------

RING = "voxel-ring-occlusion"
RING_R, RING_S = "prototype/js/renderer.js", "prototype/js/scene.js"
RING_MID = "    var ringMid = p.ring ? p.radius * (p.ringInner + p.ringOuter) * 0.5 : 0;\n"
RING_ROWS = {
    "far": "a moon beyond the far ring arc passes under it",
    "near_inner": "a moon in front of the planet but behind the near ring arc passes under that arc",
    "near_outer": "a moon nearer than the near ring arc is drawn over it",
    "rest": "the rest of each frame is drawn exactly as before",
}


def test_ring_is_a_real_vision_package():
    info = curriculum.meta(RING)
    assert info["round"] == 5 and info["modality"]["agent_inputs"] == ["image"]
    image = curriculum.agent_files(RING)["docs/ring-frame.png"]
    assert image.startswith(b"\x89PNG") and len(image) < 32768
    assert "docs/ring-frame.png" in curriculum.agent_files(RING)["TASK.md"].decode()
    assert "docs/ring-frame.png" not in curriculum.sandbox_fixtures(RING)  # agent input only, never graded


@pytest.mark.parametrize("before,after", [
    (RING_MID, "    var ringMid = p.ring ? p.radius * p.ringInner : 0;\n"),
    (RING_MID, "    var ringMid = p.ring ? p.radius * p.ringOuter : 0;\n"),
    ("    for (var i = 0; i < p.moons.length; i++) {\n      var m = p.moons[i];\n",
     "    for (var i = p.moons.length - 1; i >= 0; i--) {\n      var m = p.moons[i];\n"),
])
def test_ring_accepts_any_physically_correct_layering(before, after, tmp_path):
    assert _failed(_edited_reference(RING, RING_R, before, after), RING, tmp_path) == []


RING_ALL = [
    "a moon beyond the far ring arc passes under it",
    "a moon between the far ring arc and the planet is drawn over that arc and under the planet",
    "a moon in front of the planet but behind the near ring arc passes under that arc",
    "a moon nearer than the near ring arc is drawn over it",
    "a ringless planet still hides moons behind it",
    "a ringless planet still shows moons in front of it",
    "the rest of each frame is drawn exactly as before",
]


@pytest.mark.parametrize("path,before,after,rows", [
    # Moons nearer than the near arc are never drawn: they vanish from the frame.
    (RING_R, "    this.drawMoons(ctx, cam, p, x, y, timeMs, ringMid, Infinity);\n",
     "    this.drawMoons(ctx, cam, p, x, y, timeMs, Infinity, Infinity);\n", [3, 5, 6]),
    # Depth sign flipped: every layer is mirrored.
    (RING_S, "      depth: sinA * orbit\n", "      depth: -sinA * orbit\n", [0, 1, 2, 3, 4, 5]),
    # A moon dropped from every frame.
    (RING_R, "      var m = p.moons[i];\n", "      var m = p.moons[i];\n      if (i === 1) continue;\n", [0, 1, 2, 3, 5, 6]),
    # Far moons drawn twice.
    (RING_R, "    this.drawMoons(ctx, cam, p, x, y, timeMs, -Infinity, -ringMid);\n",
     "    this.drawMoons(ctx, cam, p, x, y, timeMs, -Infinity, -ringMid);\n"
     "    this.drawMoons(ctx, cam, p, x, y, timeMs, -Infinity, -ringMid);\n", [0, 4, 6]),
])
def test_ring_rejects_wrong_layerings(path, before, after, rows, tmp_path):
    assert _failed(_edited_reference(RING, path, before, after), RING, tmp_path) == [RING_ALL[i] for i in rows]


def test_ring_rejects_fixing_only_one_side(tmp_path):
    first = "    this.drawMoons(ctx, cam, p, x, y, timeMs, 0, ringMid);\n"
    only_far = _edited_reference(RING, RING_R, first, "    this.drawMoons(ctx, cam, p, x, y, timeMs, 0, Infinity);\n")
    files = specs.unbundle(RING, only_far)
    files[RING_R] = files[RING_R].replace(b"timeMs, ringMid, Infinity);", b"timeMs, Infinity, Infinity);")
    assert _failed(specs.bundle(files), RING, tmp_path) == [RING_ROWS["near_outer"]]


# --- Round 5 vision: airball-shared-switch (image input; browser runtime) ---------------------

SWITCH = "airball-shared-switch-v4"
SW_PATH = "frontend/packages/ui-kit/src/components/Switch.svelte"
SW_PQ = "frontend/apps/admin/src/routes/PictureQuality.svelte"
SW_ROWS = [row["original_id"] for row in json.loads(
    (curriculum.HERE / SWITCH / "hidden/rows.json").read_text())]
SW_KNOB = "<span class=\"knob\" aria-hidden=\"true\"></span>"
browser_image = pytest.mark.skipif(
    subprocess.run(["docker", "image", "inspect", "michael-replay-grader-browser:r5-amd64"],
                   capture_output=True).returncode != 0, reason="browser grader image not built on this host")


def _sw_files(**edits):
    files = specs.unbundle(SWITCH, specs.reference(SWITCH))
    for path, (old, new) in edits.items():
        text = files[path].decode()
        assert old in text, old
        files[path] = text.replace(old, new).encode()
    return specs.bundle(files)


def test_switch_is_a_browser_vision_package_without_other_airball_oracles():
    info = curriculum.meta(SWITCH)
    assert info["round"] == 5 and info["grader"]["runtime"] == "browser" and info["modality"]["agent_inputs"] == ["image"]
    agent = curriculum.agent_files(SWITCH)
    assert all(agent[p].startswith(b"\x89PNG") for p in info["modality"]["images"])
    joined = b"".join(agent.values())
    assert b"LayerVideo" not in joined and b"player-core" not in joined and b"./viewer" not in joined
    assert not any("/viewer/" in path or path.startswith("frontend/apps/viewer") for path in agent)


@browser_image
@pytest.mark.parametrize("path,old,new", [
    # The knob drawn as a pseudo-element instead of a child span.
    (SW_PATH, SW_KNOB, ""),
    # The knob placed by flex alignment instead of a transform.
    (SW_PATH, ".ab-switch.on .knob { transform: translateX(18px); background: #fff; }",
     ".ab-switch.on .knob { left: auto; right: 3px; background: #fff; }"),
])
def test_switch_accepts_other_markup_for_the_same_look(path, old, new, tmp_path):
    edits = {path: (old, new)}
    if new == "":
        files = specs.unbundle(SWITCH, specs.reference(SWITCH))
        text = files[SW_PATH].decode().replace(SW_KNOB, "").replace(".ab-switch.on .knob {", ".ab-switch.on::after {").replace(
            ".knob {", ".ab-switch::after { content: '';")
        files[SW_PATH] = text.encode()
        assert _failed(specs.bundle(files), SWITCH, tmp_path) == []
        return
    assert _failed(_sw_files(**edits), SWITCH, tmp_path) == []


@browser_image
@pytest.mark.parametrize("path,old,new,rows", [
    (SW_PATH, "onclick={() => onchange(!checked)}", "onclick={() => { checked = !checked; onchange(checked); }}", [2]),
    (SW_PATH, ".ab-switch.on .knob { transform: translateX(18px); background: #fff; }",
     ".ab-switch.on .knob { background: #fff; }", [4]),
    (SW_PATH, ".ab-switch:focus-visible { outline: none; box-shadow: var(--ab-focus-ring); }",
     ".ab-switch:focus-visible { outline: none; }", [5]),
    (SW_PQ, "disabled={busy || !ready || !s.available || auto}", "disabled={busy || !ready || !s.available}", [6, 7]),
])
def test_switch_rejects_wrong_switches(path, old, new, rows, tmp_path):
    assert _failed(_sw_files(**{path: (old, new)}), SWITCH, tmp_path) == [SW_ROWS[i] for i in rows]


@browser_image
@pytest.mark.parametrize("path,row", [
    ("frontend/apps/admin/src/routes/AppMenu.svelte", 10), ("frontend/apps/admin/src/routes/Viewers.svelte", 11)])
def test_switch_rejects_screens_that_keep_their_own_switch(path, row, tmp_path):
    files = specs.unbundle(SWITCH, specs.reference(SWITCH))
    files[path] = curriculum.agent_files(SWITCH)[path]
    assert SW_ROWS[row] in _failed(specs.bundle(files), SWITCH, tmp_path)


@browser_image
def test_switch_no_image_control_fails_exactly_the_image_only_rows():
    from benchmarks.michael.curriculum import vision_controls
    receipt = vision_controls.run(SWITCH)
    assert receipt["discriminates"], receipt["failed"]
    committed = json.loads((ROOT / f"benchmarks/michael/curriculum/MBR5-{SWITCH}-vision-control.json").read_text())
    assert committed["discriminates"] and committed["failed"] == receipt["failed"]


SW_VIEWERS = "frontend/apps/admin/src/routes/Viewers.svelte"
SW_WHY = "{sel?.current_rung && sel.current_rung !== 'R0' ? ' It has stepped down for now to keep playback smooth.' : ''}"


# v2 (coordinator ruling 2027-01-02): the Viewers state word no longer needs a <label> wrapper, scenario actions are
# bounded, and auto-why wording ignores whitespace between adjacent elements.
@browser_image
def test_switch_v2_accepts_unwrapped_viewers_switches_and_adjacent_why_sentences(tmp_path):
    files = specs.unbundle(SWITCH, specs.reference(SWITCH))
    viewers = files[SW_VIEWERS].decode()
    start = viewers.index('<label class="check">')
    head, tail = viewers[:start], viewers[start:]
    for _ in range(2):
        tail = tail.replace('<label class="check">', '<div class="check">', 1)
        tail = tail[:tail.index("</label>")] + "</div>" + tail[tail.index("</label>") + len("</label>"):]
    files[SW_VIEWERS] = (head + tail).encode()
    pq = files[SW_PQ].decode()
    assert pq.count(SW_WHY) == 1
    files[SW_PQ] = pq.replace(SW_WHY, "{#if sel?.current_rung && sel.current_rung !== 'R0'}<span>It has stepped down for now "
                              "to keep playback smooth.</span>{/if}").encode()
    assert _failed(specs.bundle(files), SWITCH, tmp_path) == []


@browser_image
def test_switch_v2_still_rejects_a_wrong_viewers_state_word(tmp_path):
    bundle = _sw_files(**{SW_VIEWERS: ("{settings.viewer.enabled ? 'on' : 'off'}", "{settings.viewer.enabled ? 'yes' : 'no'}")})
    assert _failed(bundle, SWITCH, tmp_path) == [SW_ROWS[11]]


def test_switch_v2_changes_only_the_ruled_checks():
    old, new = (json.loads((curriculum.HERE / n / "hidden/rows.json").read_text()) for n in ("airball-shared-switch", SWITCH))
    assert new == json.loads((curriculum.HERE / "airball-shared-switch-v2/hidden/rows.json").read_text())
    assert [r["original_id"] for r in old] == [r["original_id"] for r in new]
    assert [i for i, (a, b) in enumerate(zip(old, new)) if a != b] == [6, 7]
    for path in ("hidden/reference", "agent/TASK.md"):
        assert (curriculum.HERE / SWITCH / path).read_bytes() == (curriculum.HERE / "airball-shared-switch" / path).read_bytes()


def test_switch_text_leaves_screenshot_wording_to_the_images():
    text = curriculum.agent_files(SWITCH)["TASK.md"].decode()
    for wording in ("Auto: on", "you choose below", "Calibrate below", "--ab-brand", ": on`", ": off`"):
        assert wording not in text, wording


# --- Round 5 vision: voxel-ring-occlusion-v2 (defect identifiable only from the frames) ---------

RING2 = "voxel-ring-occlusion-v2"


def test_ring_v2_text_names_no_body_arc_or_rule():
    info = curriculum.meta(RING2)
    assert info["supersedes"] == RING and info["round"] == 5 and info["modality"]["images"] == ["docs/ring-frames.png"]
    assert curriculum.verifier_files(RING2)["reference"] == curriculum.verifier_files(RING)["reference"]
    text = curriculum.agent_files(RING2)["TASK.md"].decode().lower()
    for word in ("moon", "arc", "behind", "in front", "occlu", "layer", "depth", "slide", "over the", "under"):
        assert word not in text, word
    assert curriculum.retired()[RING]["superseded_by"] == "voxel-ring-occlusion-v3"


def test_ring_v2_no_image_control_fails_exactly_the_image_only_rows(tmp_path):
    from benchmarks.michael.curriculum import vision_controls
    receipt = vision_controls.run(RING2)
    assert receipt["discriminates"], receipt["failed"]
    assert json.loads((ROOT / f"benchmarks/michael/curriculum/MBR5-{RING2}-vision-control.json").read_text())["discriminates"]


def test_ring_v2_accepts_another_correct_boundary(tmp_path):
    assert _failed(_edited_reference(RING2, RING_R, RING_MID, "    var ringMid = p.ring ? p.radius * p.ringOuter : 0;\n"),
                   RING2, tmp_path) == []


RING3 = "voxel-ring-occlusion-v3"


def test_ring_v3_drops_only_the_two_ruled_rows_and_accepts_the_front_back_fix(tmp_path):
    old, new = (json.loads((curriculum.HERE / n / "hidden/rows.json").read_text()) for n in (RING2, RING3))
    assert new == [old[0], *old[3:]]
    assert curriculum.verifier_files(RING3)["reference"] == curriculum.verifier_files(RING2)["reference"]
    assert curriculum.agent_files(RING3) == curriculum.agent_files(RING2)
    # The cohort's common fix: every moon behind the planet goes under the far arc.
    agent = curriculum.agent_files(RING3)
    renderer = agent["prototype/js/renderer.js"].decode()
    far = "    if (p.ring) this.drawRingHalf(ctx, p, x, y, r, false);\n    this.drawMoons(ctx, cam, p, x, y, timeMs, false);"
    assert renderer.count(far) == 1
    fixed = renderer.replace(far, "    this.drawMoons(ctx, cam, p, x, y, timeMs, false);\n    if (p.ring) this.drawRingHalf(ctx, p, x, y, r, false);")
    bundle = specs.bundle({path: (fixed.encode() if path.endswith("renderer.js") else agent[path])
                           for path in specs.candidate_files(RING3)})
    assert _failed(bundle, RING3, tmp_path) == []


# --- Round 5: airball-scene-layers (#165 recast as a non-vision Implement package) -------------

LAYERS = "airball-scene-layers"
LROW = [row["original_id"] for row in json.loads((curriculum.HERE / LAYERS / "hidden/rows.json").read_text())]


def test_layers_accepts_an_independent_implementation_from_the_text(tmp_path):
    alternative = (Path(__file__).parent / "fixtures/airball_layers_alt.js").read_bytes()
    assert _failed(alternative, LAYERS, tmp_path) == []


@pytest.mark.parametrize("old,new,row", [
    ("const host = url.hostname.toLowerCase().replace(/\\.$/, '');", "const host = url.hostname.toLowerCase();", 3),
    ("if (DRM_MARKERS.test(`${url.pathname}?${url.search}`)) return '';", "if (DRM_MARKERS.test(url.href)) return '';", 4),
    ("const list = Array.isArray(payload?.layers) ? payload.layers.slice(0, MAX_LAYERS) : [];",
     "const list = Array.isArray(payload?.layers) ? payload.layers : [];", 11),
    ("Number(b.owner) - Number(a.owner) || ", "", 10),
    ("b.rect.w * b.rect.h - a.rect.w * a.rect.h", "a.rect.w * a.rect.h - b.rect.w * b.rect.h", 10),
    ("level: Math.min(1, Math.max(0, num(entry.layer.audio?.level, 0))),", "level: Math.min(1, Math.max(0, num(entry.layer.audio?.level, 1))),", 7),
])
def test_layers_rejects_implementations_breaking_a_stated_rule(old, new, row, tmp_path):
    source = curriculum.verifier_files(LAYERS)["reference"].decode()
    assert source.count(old) == 1, old
    assert _failed(source.replace(old, new).encode(), LAYERS, tmp_path) == [LROW[row]]


# --- Round 5 vision: airball-connect-previs (#62 design previs; browser-graded layout) ---------

CONNECT = "airball-connect-previs-v2"
CN_DIR = "specs/projects/airball-dvr/previs/"
CN_ROWS = [row["original_id"] for row in json.loads((curriculum.HERE / CONNECT / "hidden/rows.json").read_text())]


def _cn(html=(), css=()):
    files = specs.unbundle(CONNECT, specs.reference(CONNECT))
    for path, edits in ((CN_DIR + "connect.html", html), (CN_DIR + "connect.css", css)):
        text = files[path].decode()
        for old, new in edits:
            assert old in text, old
            text = text.replace(old, new)
        files[path] = text.encode()
    return specs.bundle(files)


def test_connect_text_leaves_wording_and_layout_to_the_screenshots():
    text = curriculum.agent_files(CONNECT)["TASK.md"].decode()
    for wording in ("Pick a PC", "Ask the owner", "You're in", "said no", "4821", "4 8 2 1", "Local network only",
                    "460", "centre", "center", "card", "badge", "green", "red"):
        assert not re.search(rf"\b{re.escape(wording)}\b", text, re.IGNORECASE), wording
    assert not any(path.endswith("README.md") for path in curriculum.agent_files(CONNECT))


@browser_image
def test_connect_accepts_different_markup_for_the_same_screens(tmp_path):
    bundle = _cn(html=[('class="pcs"', 'class="pc-list"'), ('class="code"', 'class="pin"')],
                 css=[(".pcs {", ".pc-list {"), (".code {", ".pin {"), (".code span {", ".pin span {"),
                      (".connect .wrap { flex: 1; display: grid; place-items: center;",
                       ".connect .wrap { flex: 1; display: flex; justify-content: center; align-items: center;")])
    assert _failed(bundle, CONNECT, tmp_path) == []


@browser_image
@pytest.mark.parametrize("html,css,rows", [
    ([], [(".connect .col { width: min(100%, 460px); display: flex; flex-direction: column; gap: var(--ab-s-5); text-align: center; align-items: center; }",
           ".connect .col { width: min(100%, 460px); margin-right: auto; display: flex; flex-direction: column; gap: var(--ab-s-5); text-align: center; align-items: center; }"),
          (".connect .wrap { flex: 1; display: grid; place-items: center;", ".connect .wrap { flex: 1; display: block;")], None),
    ([], [("border-radius: var(--ab-r-md); background: var(--ab-ink-2); box-shadow: var(--ab-e-1); font-size: var(--ab-fs-xl);",
           "border-radius: var(--ab-r-md); box-shadow: var(--ab-e-1); font-size: var(--ab-fs-xl);")], [9, 10]),
    ([], [(".big-ico { width: 88px; height: 88px; border-radius: 50%;", ".big-ico { width: 88px; height: 88px; border-radius: 4px;")], [11, 12]),
    ([("<h1>You're in</h1>", "<h1>Approved</h1>")], [], [4]),
])
def test_connect_rejects_screens_that_differ_from_the_screenshots(html, css, rows, tmp_path):
    failed = _failed(_cn(html=html, css=css), CONNECT, tmp_path)
    if rows is None:  # left-aligned column: every centring row fails, the contract rows still pass
        assert failed and not set(failed) & {CN_ROWS[0], CN_ROWS[1]} and CN_ROWS[7] in failed
    else:
        assert failed == [CN_ROWS[i] for i in rows]


@browser_image
def test_connect_no_image_control_fails_exactly_the_image_only_rows():
    from benchmarks.michael.curriculum import vision_controls
    receipt = vision_controls.run(CONNECT)
    assert receipt["discriminates"], receipt["failed"]


# v2 (coordinator ruling 2026-12-30): the approved lead accepts either ellipsis spelling, and the footer may sit a
# little above the bottom (r5b trials measured 18 px) but not in the content flow.
@browser_image
@pytest.mark.parametrize("html,css,rows", [
    ([("Starting playback…", "Starting playback...")], [], []),
    ([], [(".foot { padding: var(--ab-s-4);", ".foot { padding: var(--ab-s-4); margin-bottom: 18px;")], []),
    ([], [(".foot { padding: var(--ab-s-4);", ".foot { padding: var(--ab-s-4); margin-bottom: 120px;")], [6]),
])
def test_connect_v2_ellipsis_and_footer_tolerance(html, css, rows, tmp_path):
    assert _failed(_cn(html=html, css=css), CONNECT, tmp_path) == [CN_ROWS[i] for i in rows]


def test_connect_v2_changes_only_the_two_ruled_clauses():
    old = json.loads((curriculum.HERE / "airball-connect-previs/hidden/rows.json").read_text())
    new = json.loads((curriculum.HERE / CONNECT / "hidden/rows.json").read_text())
    changed = [(i, j) for i, (a, b) in enumerate(zip(old, new)) for j, (x, y) in enumerate(zip(a["clauses"], b["clauses"])) if x != y]
    assert len(old) == len(new) and changed == [(4, 1), (6, 5)]
    assert all({k: v for k, v in a.items() if k != "clauses"} == {k: v for k, v in b.items() if k != "clauses"}
               for a, b in zip(old, new))
    for path in ("hidden/reference", "hidden/sandbox/scenarios.mjs", "agent/TASK.md"):
        assert (curriculum.HERE / CONNECT / path).read_bytes() == (curriculum.HERE / "airball-connect-previs" / path).read_bytes()
