"""ME-005 runner: AC-ME-004 (cross_setup_run_records_condition), preflight, retries, resume, budgets."""

import json

import pytest
from conftest import FakeAgentBackend
from test_admit import make_task

from mebench import backends, config, receipts, runner


def admitted(store, name, state="admitted", **kwargs):
    task = make_task(store, name, "Write area.", **kwargs)
    receipts.write(task, receipts.build(task, mechanical={"passed": True}, executor="test",
                                        decision={"state": state, "reasons": []}))
    return task


def profile(cloud_url, local_url, *, price=None, extra_setups=(), exclusive=True):
    data = {
        "version": 1, "profile": {"name": "test"},
        "hardware": [{"id": "box", "kind": "local", "exclusive": exclusive}],
        "endpoints": [
            {"id": "cloud", "kind": "cloud", "api": "openai-compatible", "base_url": cloud_url,
             "api_key_env": "CLOUD_KEY"},
            {"id": "local", "kind": "local", "api": "openai-compatible", "base_url": local_url, "hardware": "box",
             "runtime": {"name": "llama.cpp", "server_context_tokens": 262144}}],
        "harnesses": [{"id": "claude-code", "runner": "harbor", "agent": "claude-code"},
                      {"id": "mb-native", "runner": "native"}],
        "setups": [
            {"id": "cloud-model", "model": "big-model", "endpoint": "cloud", "harness": "claude-code",
             **({"price": price} if price else {})},
            {"id": "local-qwen", "model": "qwen4", "endpoint": "local", "harness": "claude-code",
             "recipe": {"id": "q4", "base_model": "Qwen/Qwen4", "quant": "Q4_K_M"},
             "sampling": {"temperature": 0.6}},
            *extra_setups],
    }
    return config.validate(data)


def clean_ps(target_pid=4242):
    def run(cmd):
        if cmd[0] == "lsof":
            return f"{target_pid}\n"
        return (f"{target_pid} 1 /opt/llama/llama-server -m qwen4.gguf --port 8090\n"
                f"  77 1 /bin/zsh -c ollama serve\n")
    return run


@pytest.fixture
def env(tmp_path, fake_endpoint):
    cloud, local = fake_endpoint(), fake_endpoint(timings=True, cached=600)
    store = tmp_path / "store"
    store.mkdir()
    return {"tmp": tmp_path, "store": store, "cloud": cloud, "local": local}


def config_for(env, prof, backend, **kwargs):
    return runner.RunConfig(profile=prof, task_dirs=sorted(env["store"].iterdir()), results=env["tmp"] / "results",
                            run_id="r1", backends={"harbor": backend}, ps_runner=clean_ps(), **kwargs)


def trials(env, run_id="r1"):
    return [json.loads(line) for line in (env["tmp"] / "results" / run_id / "trials.jsonl").read_text().splitlines()]


def test_cross_setup_run_records_condition(env):
    admitted(env["store"], "area")
    backend = FakeAgentBackend()
    meta = runner.run(config_for(env, profile(env["cloud"].url, env["local"].url), backend))
    recs = {r["setup"]: r for r in trials(env)}
    assert set(recs) == {"cloud-model", "local-qwen"}
    for setup_id, rec in recs.items():
        assert rec["outcome"] == "pass" and rec["task"] == "acme/area" and rec["timings"]["total_s"] == 120.0
        assert rec["condition_sha256"] == meta["conditions"][setup_id]["condition_sha256"]
        assert rec["meter"]["requests"] == 2 and rec["usage"]["input_tokens"] == 2000
        assert rec["usage"]["source"] == "meter"
    assert recs["local-qwen"]["meter"]["decode_tok_s"] == 50.0 and recs["local-qwen"]["meter"]["prefill_tok_s"] == 2000.0
    assert recs["local-qwen"]["usage"]["cached_input_tokens"] == 1200
    assert recs["cloud-model"]["meter"]["decode_tok_s"] is None  # no timings, not streamed: n/a
    # both setups went through the same agent, each to its own endpoint via a per-trial proxy
    assert {r["setup"] for r in backend.runs} == {"cloud-model", "local-qwen"}
    assert all(r["base_url"].startswith("http://127.0.0.1:") for r in backend.runs)
    assert len(env["cloud"].requests) == 2 and len(env["local"].requests) == 2
    frozen = meta["conditions"]["local-qwen"]
    assert frozen["recipe"]["quant"] == "Q4_K_M" and frozen["sampling"] == {"temperature": 0.6}
    assert frozen["tasks"] == {"acme/area": meta["tasks"]["acme/area"]["sha256"]}
    assert meta["conditions"]["cloud-model"]["condition_sha256"] != frozen["condition_sha256"]
    assert meta["meter"] == {"bind": "127.0.0.1", "advertise": None, "per_trial_token": True, "note": "loopback"}
    assert all("/t/" in r["base_url"] for r in backend.runs)


def test_conditions_change_when_the_setup_changes(env):
    admitted(env["store"], "area")
    prof = profile(env["cloud"].url, env["local"].url)
    first = runner.run(config_for(env, prof, FakeAgentBackend()))["conditions"]["local-qwen"]["condition_sha256"]
    prof["setups"][1]["sampling"] = {"temperature": 0.0}
    cfg = config_for(env, prof, FakeAgentBackend())
    cfg.run_id = "r2"
    second = runner.run(cfg)["conditions"]["local-qwen"]["condition_sha256"]
    assert first != second


def test_preflight_refuses_a_box_with_another_server(env):
    admitted(env["store"], "area")
    cfg = config_for(env, profile(env["cloud"].url, env["local"].url), FakeAgentBackend())
    cfg.ps_runner = lambda cmd: "4242\n" if cmd[0] == "lsof" else (
        "4242 1 llama-server --port 8090\n5150 1 /usr/local/bin/ollama serve\n")
    meta = runner.run(cfg)
    assert [r["setup"] for r in trials(env)] == ["cloud-model"]
    reason = meta["skipped_setups"][0]
    assert reason["setup"] == "local-qwen" and "other model server resident on box: ollama (pid 5150)" in reason["reason"]


def test_preflight_refuses_an_unreachable_endpoint(env):
    admitted(env["store"], "area")
    prof = profile(env["cloud"].url, "http://127.0.0.1:9/v1")
    meta = runner.run(config_for(env, prof, FakeAgentBackend()))
    assert "endpoint not answering" in meta["skipped_setups"][0]["reason"]


def test_harness_errors_are_retried_once_and_both_attempts_kept(env):
    admitted(env["store"], "area")
    backend = FakeAgentBackend(script={("cloud-model", "area"): ["error", "pass"],
                                       ("local-qwen", "area"): ["error", "error"]})
    runner.run(config_for(env, profile(env["cloud"].url, env["local"].url), backend))
    recs = trials(env)
    cloud = [r for r in recs if r["setup"] == "cloud-model"]
    assert [(r["attempt"], r["outcome"], r["retry_of"]) for r in cloud] == [(1, "error", None), (2, "pass", 1)]
    assert [r["outcome"] for r in recs if r["setup"] == "local-qwen"] == ["error", "error"]


def test_resume_skips_finished_trials(env):
    admitted(env["store"], "area")
    prof = profile(env["cloud"].url, env["local"].url)
    runner.run(config_for(env, prof, FakeAgentBackend(script={("cloud-model", "area"): ["error", "error"]})))
    again = FakeAgentBackend()
    meta = runner.run(config_for(env, prof, again))
    assert again.runs == [] and meta["summary"]["resumed"] == 2
    assert len(trials(env)) == 3


def test_only_admitted_tasks_and_runnable_setups_are_planned(env):
    admitted(env["store"], "good")
    admitted(env["store"], "maybe", state="provisional")
    make_task(env["store"], "unreviewed", "Write area.")
    native = {"id": "michael-native", "model": "m", "endpoint": "cloud", "harness": "mb-native"}
    disabled = {"id": "off", "model": "m", "endpoint": "cloud", "harness": "claude-code", "enabled": False}
    prof = profile(env["cloud"].url, env["local"].url, extra_setups=(native, disabled))
    meta = runner.run(config_for(env, prof, FakeAgentBackend(), repeats=2))
    assert {r["task"] for r in trials(env)} == {"acme/good"}
    assert len(trials(env)) == 4  # 2 setups x 1 task x 2 repeats
    assert {s["task"]: s["reason"] for s in meta["skipped_tasks"]} == {
        "acme/maybe": "admission: provisional", "acme/unreviewed": "admission: no receipt"}
    assert meta["skipped_setups"] == [{"setup": "michael-native", "reason": "native runner is a profile plug-in "
                                       "(ME-012); only rubric tasks run for this setup"}]
    cfg = config_for(env, prof, FakeAgentBackend(), include_provisional=True, setups=["cloud-model"])
    cfg.run_id = "r2"
    runner.run(cfg)
    assert {r["task"] for r in trials(env, "r2")} == {"acme/good", "acme/maybe"}


PRICE = {"mode": "per-token", "input_usd_per_mtok": 10, "output_usd_per_mtok": 100}


def test_budget_refuses_an_over_cap_plan_before_starting(env):
    admitted(env["store"], "area")
    backend = FakeAgentBackend()
    with pytest.raises(runner.PlanError, match="exceeds max_cost_usd"):
        runner.run(config_for(env, profile(env["cloud"].url, env["local"].url, price=PRICE), backend,
                              max_cost_usd=1.0, repeats=3))
    assert backend.runs == []


def test_budget_stops_launching_once_spent(env):
    for name in ("a", "b", "c"):
        admitted(env["store"], name)
    prof = profile(env["cloud"].url, env["local"].url, price=PRICE)
    prof["budgets"] = {"estimate_tokens_per_trial": {"input_tokens": 100, "output_tokens": 10}}
    meta = runner.run(config_for(env, prof, FakeAgentBackend(), max_cost_usd=0.025, setups=["cloud-model"]))
    recs = trials(env)
    assert [r["cost_usd"] for r in recs] == [0.03]  # 2000 in x $10/M + 100 out x $100/M
    assert meta["summary"]["not_run_budget"] == 2 and "max_cost_usd" in meta["summary"]["stopped"]


def test_unknown_setup_is_a_plan_error(env):
    admitted(env["store"], "area")
    with pytest.raises(runner.PlanError, match="unknown setups: nope"):
        runner.run(config_for(env, profile(env["cloud"].url, env["local"].url), FakeAgentBackend(), setups=["nope"]))


class FakeInspect:
    name = "fake-inspect"

    def __init__(self, log):
        self.log, self.calls = log, []

    def run(self, task_file, setup, endpoint, base_url, job, epochs=1):
        self.calls.append({"task_file": task_file, "epochs": epochs, "base_url": base_url})
        return backends.trials_from_inspect(self.log)


def test_inspect_setups_run_inspect_tasks_one_record_per_sample(env, fixtures_dir):
    admitted(env["store"], "area")
    inspect_dir = env["store"] / "arith"
    inspect_dir.mkdir()
    (inspect_dir / "arith.py").write_text("# inspect task\n")
    (inspect_dir / "task.toml").write_text(
        '[task]\nname = "acme/arith"\n\n[metadata.mebench]\nwork_type = "qa"\nsplit = "dev"\nversion = 1\n'
        'kind = "inspect"\ninspect_task = "arith.py"\n\n[metadata.mebench.provenance]\nsource_repo = "acme/evals"\n')
    prof = profile(env["cloud"].url, env["local"].url)
    prof["harnesses"].append({"id": "plain", "runner": "inspect"})
    prof["setups"].append({"id": "cloud-plain", "model": "big-model", "endpoint": "cloud", "harness": "plain"})
    log = json.loads((fixtures_dir / "inspect" / "arith-mockllm.json").read_text())
    fake = FakeInspect(log)
    cfg = config_for(env, config.validate(prof), FakeAgentBackend(), setups=["cloud-plain"], repeats=2)
    cfg.backends["inspect"] = fake
    runner.run(cfg)
    recs = trials(env)
    assert [(r["task"], r["outcome"]) for r in recs] == [("acme/arith#1", "pass"), ("acme/arith#2", "fail")]
    assert fake.calls[0]["epochs"] == 2 and recs[0]["admission"] == "not reviewed (inspect task)"
    assert recs[0]["usage"]["output_tokens"] == 33


def test_budget_survives_resume(env):
    for name in ("a", "b", "c"):
        admitted(env["store"], name)
    prof = profile(env["cloud"].url, env["local"].url, price=PRICE)
    prof["budgets"] = {"estimate_tokens_per_trial": {"input_tokens": 100, "output_tokens": 10}}
    runner.run(config_for(env, prof, FakeAgentBackend(), max_cost_usd=0.025, setups=["cloud-model"]))
    again = FakeAgentBackend()
    with pytest.raises(runner.PlanError, match=r"already spent"):
        runner.run(config_for(env, prof, again, max_cost_usd=0.025, setups=["cloud-model"]))
    assert again.runs == [] and len(trials(env)) == 1
    meta = runner.run(config_for(env, prof, again, max_cost_usd=1.0, setups=["cloud-model"]))
    assert len(again.runs) == 2 and meta["summary"]["spent_usd"] == pytest.approx(0.09)


class ErroringInspect(FakeInspect):
    def run(self, task_file, setup, endpoint, base_url, job, epochs=1):
        self.calls.append(job)
        return {"outcome": "error", "reward": None, "error": "inspect eval error: 0/2 samples", "usage": {},
                "timings": {}}


def test_failed_inspect_evals_are_recorded_retried_and_resumable(env, fixtures_dir):
    inspect_dir = env["store"] / "arith"
    inspect_dir.mkdir()
    (inspect_dir / "arith.py").write_text("# inspect task\n")
    (inspect_dir / "task.toml").write_text(
        '[task]\nname = "acme/arith"\n\n[metadata.mebench]\nwork_type = "qa"\nsplit = "dev"\nversion = 1\n'
        'kind = "inspect"\ninspect_task = "arith.py"\n\n[metadata.mebench.provenance]\nsource_repo = "acme/evals"\n')
    prof = profile(env["cloud"].url, env["local"].url)
    prof["harnesses"].append({"id": "plain", "runner": "inspect"})
    prof["setups"].append({"id": "cloud-plain", "model": "big-model", "endpoint": "cloud", "harness": "plain"})
    fake = ErroringInspect(None)
    cfg = config_for(env, config.validate(prof), FakeAgentBackend(), setups=["cloud-plain"])
    cfg.backends["inspect"] = fake
    runner.run(cfg)
    assert [r["outcome"] for r in trials(env)] == ["error", "error"] and len(fake.calls) == 2
    (inspect_dir / "__pycache__").mkdir()
    (inspect_dir / "__pycache__" / "arith.cpython-312.pyc").write_bytes(b"bytecode")
    runner.run(cfg)
    assert len(fake.calls) == 2  # same condition after bytecode appeared: nothing reruns
