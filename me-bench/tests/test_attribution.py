"""ME-006: AC-ME-005 (failures_are_attributed) plus the deterministic rules and the panel agreement rule."""

import json

import pytest
from conftest import FakeAgentBackend
from test_runner import admitted, config_for, env, profile, trials  # noqa: F401 (env is a fixture)

from mebench import attribution, report, runner


class Judge:
    def __init__(self, causes, confidence=0.9, raw=None):
        self.model, self.causes, self.confidence, self.raw, self.calls = "judge", causes, confidence, raw, []

    def complete(self, messages):
        payload = json.loads(messages[1]["content"])
        self.calls.append(payload)
        if self.raw is not None:
            return self.raw
        cause = self.causes[payload["task"]]
        return json.dumps({"cause": cause, "confidence": self.confidence, "evidence": [f"{payload['task']} log"]})


CAUSES = {"acme/broken": "task", "acme/hard": "model"}


def panel(*judges, **kwargs):
    judges = judges or (Judge(CAUSES), Judge(CAUSES))
    return attribution.AttributionConfig(
        attributors=[attribution.Attributor(f"j{i}", fam, j) for i, (j, fam) in enumerate(zip(judges, ["anthropic", "openai"]))],
        **kwargs)


@pytest.fixture
def scenario(env):
    for name in ("good", "broken", "hard", "infra"):
        admitted(env["store"], name)
    script = {("cloud-model", "broken"): ["fail"], ("local-qwen", "broken"): ["fail"],
              ("local-qwen", "hard"): ["fail"],
              ("local-qwen", "infra"): ["error", "error", "pass"]}
    backend = FakeAgentBackend(script=script)
    prof = profile(env["cloud"].url, env["local"].url)
    runner.run(config_for(env, prof, backend))
    return env, prof, backend


def test_failures_are_attributed(scenario, monkeypatch):
    env, prof, backend = scenario
    run_dir = env["tmp"] / "results" / "r1"
    lines = [json.loads(line) for line in (run_dir / "trials.jsonl").read_text().splitlines()]
    for rec in lines:
        if rec["outcome"] == "error":
            rec["error"] = "DockerError: Cannot connect to the Docker daemon"
    (run_dir / "trials.jsonl").write_text("".join(json.dumps(r) + "\n" for r in lines))

    judges = (Judge(CAUSES), Judge(CAUSES))
    new = attribution.attribute_run(run_dir, attribution.task_index(sorted(env["store"].iterdir())), panel(*judges))
    by = {(r["setup"], r["task"]): r for r in new}
    assert {k: (r["cause"], r["method"]) for k, r in by.items()} == {
        ("cloud-model", "acme/broken"): ("task", "panel"), ("local-qwen", "acme/broken"): ("task", "panel"),
        ("local-qwen", "acme/hard"): ("model", "panel"),
        ("local-qwen", "acme/infra"): ("harness", "deterministic")}
    assert by[("local-qwen", "acme/infra")]["rule"] == "infrastructure-error"
    assert by[("local-qwen", "acme/infra")]["action"] == "rerun_once"
    assert by[("local-qwen", "acme/hard")]["counts_as_model_failure"] is True
    assert all(r["receipt_sha256"] and len(r["verdicts"]) == 2 for r in new if r["method"] == "panel")
    seen = judges[0].calls[0]
    assert "Write area." in seen["instruction"] and seen["admission"]["state"] == "admitted"
    assert {p["setup"] for p in judges[0].calls[2]["other_setups_on_this_task"]} == {"cloud-model"}
    assert attribution.attribute_run(run_dir, {}, panel()) == []  # receipts are not duplicated

    # The harness fault is rerun once on resume; nothing else is.
    again = FakeAgentBackend(script={("local-qwen", "infra"): ["pass"]})
    runner.run(config_for(env, prof, again))
    assert [(r["setup"], r["task"]) for r in again.runs] == [("local-qwen", "infra")]
    rerun = [r for r in trials(env) if r.get("rerun_reason")]
    assert len(rerun) == 1 and rerun[0]["rerun_reason"] == "attribution: harness" and rerun[0]["outcome"] == "pass"
    runner.run(config_for(env, prof, again))
    assert len(again.runs) == 1  # only once

    data = report.build([run_dir])
    rows = data["sections"]["private"]
    local = next(v for k, v in rows.items() if k.startswith("local-qwen@"))
    cloud = next(v for k, v in rows.items() if k.startswith("cloud-model@"))
    assert (cloud["trials"], cloud["passes"]) == (3, 3)  # broken excluded for every setup
    assert (local["trials"], local["passes"]) == (3, 2) and local["attribution"]["model"] == 1
    assert any("task acme/broken excluded for every setup (2 trials)" in d for d in data["disclosures"])
    assert any("rerun after attribution: local-qwen acme/infra" in d for d in data["disclosures"])
    assert data["attribution_coverage"] == 1.0
    assert "Failures attributed (model / task / harness): 100%" in report.markdown(data)


@pytest.mark.parametrize("judges,cause", [
    ((Judge(CAUSES), Judge({"acme/hard": "task"})), "unresolved"),  # disagree
    ((Judge(CAUSES, confidence=0.5), Judge(CAUSES)), "unresolved"),  # not confident
    ((Judge(CAUSES), Judge(CAUSES, raw="it's the model")), "unresolved"),  # broken judge = missing family
])
def test_panel_needs_confident_agreement_across_families(scenario, judges, cause):
    env, _, _ = scenario
    run_dir = env["tmp"] / "results" / "r1"
    new = attribution.attribute_run(run_dir, {}, panel(*judges))
    hard = next(r for r in new if r["task"] == "acme/hard")
    assert hard["cause"] == cause and hard["action"] == "rerun_once_then_reattribute"
    assert hard["counts_as_model_failure"] is True


def test_same_family_judges_do_not_resolve(scenario):
    env, _, _ = scenario
    cfg = attribution.AttributionConfig(attributors=[attribution.Attributor("a", "openai", Judge(CAUSES)),
                                                     attribution.Attributor("b", "openai", Judge(CAUSES))])
    new = attribution.attribute_run(env["tmp"] / "results" / "r1", {}, cfg)
    assert {r["cause"] for r in new if r["method"] == "panel"} == {"unresolved"}


@pytest.mark.parametrize("trial,cause,rule", [
    ({"outcome": "error", "error": "RuntimeError: AgentTimeoutError: agent exceeded 3600s"}, "model", "budget-noncompletion"),
    ({"outcome": "error", "error": "harbor not found: /x"}, "harness", "infrastructure-error"),
    ({"outcome": "fail", "meter": {"requests": 3, "errors": 3}}, "harness", "endpoint-failed"),
    ({"outcome": "error", "error": "weird"}, "harness", "unclassified-error"),
    ({"outcome": "fail", "meter": {"requests": 3, "errors": 1}}, None, None),
])
def test_deterministic_rules(trial, cause, rule):
    found = attribution.deterministic(trial)
    assert (found or {}).get("cause") == cause and (found or {}).get("rule") == rule
