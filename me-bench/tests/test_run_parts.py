import json
import urllib.error
import urllib.request

import pytest

from mebench import backends, budget, conditions, config, meters, preflight, report


# --- backends: real-schema fixtures (Harbor TrialResult, Inspect EvalLog) ----------------------

@pytest.mark.parametrize("name,outcome,reward", [("pass", "pass", 1.0), ("fail", "fail", 0.0), ("error", "error", None)])
def test_harbor_trial_results(fixtures_dir, name, outcome, reward):
    trial = backends.trial_from_harbor(json.loads((fixtures_dir / "harbor" / f"{name}.json").read_text()))
    assert (trial["outcome"], trial["reward"]) == (outcome, reward)
    assert trial["timings"]["total_s"] == 300.0
    if name != "error":
        assert trial["timings"]["agent_s"] == 240.0 and trial["timings"]["environment_setup_s"] == 20.0
        assert trial["usage"]["input_tokens"] == 120000 and trial["usage"]["cached_input_tokens"] == 90000
        assert trial["usage"]["cost_usd"] is None
    else:
        assert "AgentTimeoutError" in trial["error"] and trial["usage"]["input_tokens"] is None


def test_harbor_command_for_local_cloud_and_copilot(tmp_path, monkeypatch):
    backend = backends.HarborBackend(harbor="harbor", jobs_dir=tmp_path)
    harness = {"agent": "claude-code", "agent_kwargs": {"max_turns": 50}, "agent_env": {"TOKEN": "${MY_TOKEN}"}}
    monkeypatch.setenv("MY_TOKEN", "t0k")
    local = {"id": "box", "api": "openai-compatible", "base_url": "http://box:8090/v1"}
    cmd = backend.command(tmp_path / "t", {"model": "qwen4", "sampling": {"reasoning_effort": "high"}}, local,
                          harness, "http://127.0.0.1:5555/v1", "job1")
    assert cmd[:10] == ["harbor", "run", "-p", str(tmp_path / "t"), "-a", "claude-code", "-m", "openai/qwen4",
                        "-e", "docker"]
    for pair in (["--base-url", "http://127.0.0.1:5555/v1"], ["--allow-agent-host", "127.0.0.1"],
                 ["--api-format", "openai_chat_completions"], ["--effort", "high"], ["--ak", "max_turns=50"],
                 ["--ae", "TOKEN=t0k"], ["--job-name", "job1"]):
        i = cmd.index(pair[0])
        assert cmd[i:i + 2] == pair
    cloud = {"id": "anthropic", "api": "anthropic", "api_key_env": "ANTHROPIC_API_KEY"}
    cmd = backend.command(tmp_path / "t", {"model": "anthropic/claude-sonnet-5.5"}, cloud, {"agent": "claude-code"},
                          None, "j")
    assert "--base-url" not in cmd and cmd[cmd.index("--api-key-name") + 1] == "ANTHROPIC_API_KEY"
    assert cmd[cmd.index("-m") + 1] == "anthropic/claude-sonnet-5.5"
    copilot = backend.command(tmp_path / "t", {"model": "claude-sonnet-5.5"}, {"id": "c", "api": "copilot"},
                              {"agent": "copilot-cli"}, None, "j")
    assert "--api-format" not in copilot and copilot[copilot.index("-a") + 1] == "copilot-cli"


def test_harbor_backend_reports_missing_results_as_errors(tmp_path):
    trial = backends.HarborBackend(harbor=str(tmp_path / "no-harbor"), jobs_dir=tmp_path).run(
        tmp_path, {"model": "m"}, {"id": "e", "api": "openai"}, {"agent": "a"}, None, "j")
    assert trial["outcome"] == "error" and "harbor not found" in trial["error"]


def test_inspect_log_to_trials(fixtures_dir):
    trials = backends.trials_from_inspect(json.loads((fixtures_dir / "inspect" / "arith-mockllm.json").read_text()))
    assert [(t["sample"], t["outcome"], t["reward"]) for t in trials] == [("1", "pass", 1.0), ("2", "fail", 0.0)]
    assert trials[0]["usage"]["input_tokens"] == 6 and trials[0]["usage"]["output_tokens"] == 33
    assert trials[0]["timings"]["total_s"] > 0


def test_inspect_command_for_a_local_server(tmp_path, monkeypatch):
    monkeypatch.setenv("BOX_KEY", "k")
    cmd, env = backends.InspectBackend().command(
        tmp_path / "t.py", {"model": "qwen4", "sampling": {"temperature": 0.6, "reasoning_effort": "high"},
                            "limits": {"output_tokens": 4096}},
        {"id": "ai-01-halogen", "api": "openai-compatible", "api_key_env": "BOX_KEY"},
        "http://127.0.0.1:5555/v1", tmp_path / "logs", 3)
    assert cmd[:5] == ["inspect", "eval", str(tmp_path / "t.py"), "--model", "openai-api/ai-01-halogen/qwen4"]
    assert env == {"AI_01_HALOGEN_API_KEY": "k"}
    for pair in (["--model-base-url", "http://127.0.0.1:5555/v1"], ["--epochs", "3"], ["--temperature", "0.6"],
                 ["--reasoning-effort", "high"], ["--max-tokens", "4096"], ["--log-format", "json"]):
        assert cmd[cmd.index(pair[0]) + 1] == pair[1]


# --- meters --------------------------------------------------------------------------------------

def _post(url, body):
    req = urllib.request.Request(url + "/chat/completions", data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json"})
    return urllib.request.urlopen(req, timeout=10).read()


def test_proxy_is_transparent_and_records_server_timings(fake_endpoint):
    upstream = fake_endpoint(timings=True, cached=400)
    with meters.MeteringProxy(upstream.url) as proxy:
        body = json.loads(_post(proxy.url, {"model": "m", "messages": []}))
        assert body["choices"][0]["message"]["content"] == "ok"
        stream = _post(proxy.url, {"model": "m", "stream": True, "messages": []})
        assert stream.endswith(b"data: [DONE]\n\n")
        urllib.request.urlopen(proxy.url + "/models", timeout=5).read()
    assert [r["path"] for r in upstream.requests] == ["/v1/chat/completions"] * 2
    assert len(proxy.records) == 2  # GET /models isn't a model call
    summary = meters.summarize(proxy.records)
    assert summary["requests"] == 2 and summary["input_tokens"] == 2000 and summary["output_tokens"] == 100
    assert summary["cached_input_tokens"] == 800
    assert (summary["prefill_tok_s"], summary["decode_tok_s"], summary["speed_source"]) == (2000.0, 50.0,
                                                                                             "server timings")
    assert summary["ttft_s_median"] is not None


def test_stream_timing_fallback_and_unknowns_stay_none(fake_endpoint):
    upstream = fake_endpoint()
    with meters.MeteringProxy(upstream.url) as proxy:
        _post(proxy.url, {"model": "m", "stream": True, "messages": []})
    summary = meters.summarize(proxy.records)
    assert summary["speed_source"] == "client stream timing" and summary["prefill_tok_s"] is None
    assert meters.summarize([]) is None
    no_usage = meters.summarize([{"path": "/v1/chat/completions", "seconds": 1.0, "status": 200}])
    assert no_usage["input_tokens"] is None and no_usage["decode_tok_s"] is None


def test_anthropic_usage_counts_cache_in_input():
    rec = {"path": "/v1/messages", "seconds": 1.0, "status": 200,
           "usage": {"input_tokens": 50, "cache_read_input_tokens": 20000, "cache_creation_input_tokens": 950,
                     "output_tokens": 10}}
    summary = meters.summarize([rec])
    assert (summary["input_tokens"], summary["cached_input_tokens"]) == (21000, 20000)
    cost, _ = budget.price_trial({"mode": "per-token", "input_usd_per_mtok": 3, "output_usd_per_mtok": 15,
                                  "cached_input_usd_per_mtok": 0.3}, summary)
    assert cost > 0


def test_incomplete_inspect_logs_are_errors(tmp_path, fixtures_dir, monkeypatch):
    log = json.loads((fixtures_dir / "inspect" / "arith-mockllm.json").read_text())
    log["status"], log["results"]["completed_samples"], log["samples"] = "error", 1, log["samples"][:1]
    logs = tmp_path / "j"
    logs.mkdir()
    (logs / "x.json").write_text(json.dumps(log))
    monkeypatch.setattr(backends.subprocess, "run", lambda *a, **k: type("P", (), {"stdout": "", "stderr": "boom"})())
    result = backends.InspectBackend(logs_dir=tmp_path).run(tmp_path / "t.py", {"model": "m"},
                                                           {"id": "e", "api": "openai"}, None, "j")
    assert result["outcome"] == "error" and "1/2 samples" in result["error"]


def test_content_hash_ignores_bytecode(tmp_path):
    from mebench import harbor_task
    (tmp_path / "a.py").write_text("x = 1\n")
    before = harbor_task.content_hash(tmp_path)
    (tmp_path / "__pycache__").mkdir()
    (tmp_path / "__pycache__" / "a.cpython-312.pyc").write_bytes(b"\0")
    assert harbor_task.content_hash(tmp_path) == before


def test_proxy_requires_its_per_trial_token(fake_endpoint):
    upstream = fake_endpoint()
    with meters.MeteringProxy(upstream.url) as proxy, meters.MeteringProxy(upstream.url) as other:
        assert proxy.token != other.token and f"/t/{proxy.token}/v1" in proxy.url
        bare = proxy.url.replace(f"/t/{proxy.token}", "")
        for url in (bare, proxy.url.replace(proxy.token, other.token)):
            with pytest.raises(urllib.error.HTTPError) as exc:
                _post(url, {"model": "m"})
            assert exc.value.code == 403
        _post(proxy.url, {"model": "m"})
    assert proxy.refused == 2 and len(upstream.requests) == 1 and len(proxy.records) == 1
    assert proxy.token not in json.dumps(proxy.records)


def test_docker_bind_is_container_reachable_only():
    mac = meters.docker_bind("Darwin", run=lambda cmd: pytest.fail("no docker calls on macOS"))
    assert (mac["bind"], mac["advertise"]) == ("127.0.0.1", "host.docker.internal")
    seen = []
    linux = meters.docker_bind("Linux", run=lambda cmd: seen.append(cmd) or "172.17.0.1\n")
    assert (linux["bind"], linux["advertise"]) == ("172.17.0.1", "172.17.0.1")
    assert seen[0][:4] == ["docker", "network", "inspect", "bridge"]
    with pytest.raises(RuntimeError, match="bridge gateway"):
        meters.docker_bind("Linux", run=lambda cmd: "")


def test_proxy_records_upstream_failures():
    with meters.MeteringProxy("http://127.0.0.1:9/v1") as proxy:
        with pytest.raises(urllib.error.HTTPError):
            _post(proxy.url, {"model": "m"})
    assert proxy.records[0]["status"] == 502 and "error" in proxy.records[0]


# --- preflight -------------------------------------------------------------------------------------

PS = """  101     1 /opt/homebrew/bin/llama-server -m q.gguf --port 8090
  202     1 /bin/zsh -c ollama serve
  303     1 /usr/bin/python3 -m vllm.entrypoints.openai.api_server
  404     1 /usr/bin/grep llama-server
  505     1 /Applications/LM Studio.app/Contents/MacOS/LM Studio
"""


def test_server_detection_skips_wrappers():
    assert preflight.servers(PS, with_ppid=True) == [(101, "llama.cpp"), (303, "vllm"), (505, "lmstudio")]


def test_the_target_servers_own_children_are_not_other_servers():
    endpoint = {"id": "e", "kind": "local", "base_url": "http://127.0.0.1:11434/v1", "runtime": {"name": "ollama"}}
    listing = ("10 1 /usr/local/bin/ollama serve\n11 10 /usr/local/bin/ollama runner --model m --port 5555\n"
               "12 11 /usr/local/bin/ollama runner --helper\n20 1 /usr/local/bin/ollama serve --other\n")
    result = preflight.check_endpoint(endpoint, {"id": "mac", "kind": "local"},
                                      run=lambda cmd: "10\n" if cmd[0] == "lsof" else listing, probe=lambda u: None)
    assert result["refusals"] == ["other model server resident on mac: ollama (pid 20)"]


def test_local_and_remote_preflight():
    endpoint = {"id": "e", "kind": "local", "base_url": "http://127.0.0.1:8090/v1", "runtime": {"name": "llama.cpp"}}
    local = {"id": "mac", "kind": "local", "exclusive": True}
    seen = []

    def run(cmd):
        seen.append(cmd)
        return "101\n" if cmd[0] == "lsof" else PS

    result = preflight.check_endpoint(endpoint, local, run=run, probe=lambda url: None)
    assert result["target_pid"] == 101 and result["refusals"] == [
        "other model server resident on mac: vllm (pid 303)", "other model server resident on mac: lmstudio (pid 505)"]
    assert seen[0] == ["lsof", "-nP", "-iTCP:8090", "-sTCP:LISTEN", "-t"]
    assert seen[1] == ["ps", "-axww", "-o", "pid=,ppid=,args="]
    remote = {"id": "ai-01", "kind": "remote", "host": "100.78.2.50", "exclusive": True}
    halogen = {**endpoint, "runtime": {"name": "halogen"}}
    result = preflight.check_endpoint(halogen, remote, run=lambda cmd: "7 /opt/halogen/bin/halogen serve\n",
                                      probe=lambda url: None)
    assert result["refusals"] == []
    result = preflight.check_endpoint(halogen, remote, run=lambda cmd: "7 halogen\n8 llama-server\n",
                                      probe=lambda url: "ConnectionRefusedError")
    assert result["refusals"] == ["endpoint not answering: ConnectionRefusedError",
                                  "other model server resident on ai-01: llama.cpp (pid 8)"]
    shared = preflight.check_endpoint(endpoint, {**local, "exclusive": False}, run=run, probe=lambda url: None)
    assert shared["refusals"] == []


def test_health_probe(fake_endpoint):
    assert preflight.health(fake_endpoint().url) is None
    assert preflight.health("http://127.0.0.1:9/v1", timeout=1)


# --- conditions and budget ---------------------------------------------------------------------------

def test_frozen_condition_is_stable_and_excludes_prices():
    prof = config.validate(__import__("yaml").safe_load(config.example_text()))
    a = conditions.freeze(prof, "qwen4-local-claude-code", tasks={"t": "1"})
    assert a == conditions.freeze(prof, "qwen4-local-claude-code", tasks={"t": "1"})
    assert "economics" not in a["hardware"] and "price" not in json.dumps(a)
    assert a["endpoint"]["id"] == "gpu-box-vllm" and a["recipe"]["quant"] == "fp8"
    assert a["condition_sha256"] != conditions.freeze(prof, "qwen4-local-claude-code",
                                                      tasks={"t": "2"})["condition_sha256"]


def test_trial_pricing_never_invents_zero():
    per_token = {"mode": "per-token", "input_usd_per_mtok": 3, "output_usd_per_mtok": 15, "cached_input_usd_per_mtok": 0.3}
    assert budget.price_trial(per_token, {"input_tokens": 1_000_000, "cached_input_tokens": 500_000,
                                          "output_tokens": 100_000}) == (3.15, "per-token price")
    assert budget.price_trial(per_token, {"input_tokens": None, "output_tokens": 5}) == (None, "tokens unknown")
    assert budget.price_trial({"mode": "credits", "usd_per_credit": 0.01}, {"credits": 12}) == (0.12, "credits")
    assert budget.price_trial({"mode": "credits", "usd_per_credit": 0.01}, {})[0] is None
    assert budget.price_trial({"mode": "hardware"}, {"input_tokens": 1})[0] is None
    assert budget.price_trial(None, {"cost_usd": 0.4}) == (0.4, "agent-reported")
    assert budget.price_trial(None, {}) == (None, "unpriced")
    assert budget.estimate(per_token, 10) == 7.5 and budget.estimate({"mode": "hardware"}, 10) is None


# --- report (AC-ME-006 report_metrics_and_na) ----------------------------------------------------

def _trial(setup, task, outcome, *, repeat=1, attempt=1, cost=0.02, meter=None, source="mined", cond="a" * 64,
           total=100.0, usage=None, work_type="implement"):
    return {"run_id": "r", "setup": setup, "condition_sha256": cond, "task": task, "repeat": repeat,
            "attempt": attempt, "retry_of": attempt - 1 if attempt > 1 else None, "outcome": outcome,
            "error": "boom" if outcome == "error" else None, "timings": {"total_s": total}, "usage": usage or {},
            "cost_usd": cost, "cost_source": "per-token price" if cost is not None else "hardware", "meter": meter,
            "source": source, "work_type": work_type, "admission": "admitted"}


def _write_run(tmp_path, trials, conds):
    run = tmp_path / "r"
    run.mkdir()
    (run / "run.json").write_text(json.dumps({"run_id": "r", "conditions": conds, "skipped_setups": [],
                                              "skipped_tasks": [], "summary": {}}))
    (run / "trials.jsonl").write_text("".join(json.dumps(t) + "\n" for t in trials))
    return run


def _cond(setup, sha):
    return {"setup_id": setup, "condition_sha256": sha, "model": "m", "recipe": None, "sampling_profile": None,
            "endpoint": {"id": "e"}, "harness": {"id": "h"}, "disclosures": []}


def test_report_metrics_and_na(tmp_path):
    cloud, local = "c" * 64, "l" * 64
    meter = {"input_tokens": 1000, "output_tokens": 100, "prefill_tok_s": 500.0, "decode_tok_s": 25.0,
             "ttft_s_median": 1.5}
    trials = [
        _trial("cloud", "t1", "pass", cond=cloud, total=80, usage={"input_tokens": 1000, "cached_input_tokens": 250}),
        _trial("cloud", "t2", "pass", cond=cloud, total=120, usage={"input_tokens": 1000, "cached_input_tokens": 750}),
        _trial("cloud", "t3", "error", cond=cloud),
        _trial("cloud", "t3", "fail", cond=cloud, attempt=2),
        _trial("local", "t1", "pass", cond=local, cost=None, meter=meter),
        _trial("local", "t2", "fail", cond=local, cost=None, meter={**meter, "output_tokens": 300, "decode_tok_s": 50.0}),
        _trial("local", "t3", "error", cond=local, cost=None),
        _trial("local", "t3", "error", cond=local, cost=None, attempt=2),
        _trial("cloud", "swepro-1", "fail", cond=cloud, source="public-eval"),
    ]
    data = report.build([_write_run(tmp_path, trials, {"cloud": _cond("cloud", cloud), "local": _cond("local", local)})])
    c, l_ = data["sections"]["private"]["cloud@cccccccc"], data["sections"]["private"]["local@llllllll"]
    assert (c["trials"], c["passes"], c["errors_excluded"], c["retries"]) == (3, 2, 0, 1)
    assert c["pass_rate_ci95"] == pytest.approx([0.2077, 0.9385], abs=1e-3)
    assert c["median_seconds_to_verified"] == 100.0 and c["cached_pct"] == 50.0
    assert c["total_cost_usd"] == 0.08 and c["cost_per_pass_usd"] == 0.04  # all 4 attempts paid, 2 passes
    assert c["input_tok_s"] is None and c["output_tok_s"] is None and c["energy_per_pass_wh"] is None
    assert c["energy_note"] == "no energy meter"
    assert (l_["trials"], l_["errors_excluded"]) == (2, 1)
    assert l_["output_tok_s"] == 40.0  # token-weighted: 400 tokens / (4 s + 6 s)
    assert l_["cost_per_pass_usd"] is None and l_["cost_note"] == "hardware"
    assert data["sections"]["public-eval"]["cloud@cccccccc"]["trials"] == 1
    assert "swepro-1" not in json.dumps(data["work_types"])
    assert any("error excluded: local t3" in d for d in data["disclosures"])
    md = report.markdown(data)
    assert "## Public evals (separate; never pooled)" in md
    assert "| local@llllllll | 50% |" in md and "n/a (hardware)" in md and "n/a (no energy meter)" in md
    assert "| $0.0400 |" in md and " 0% |" not in md.split("## Public")[0].split("cloud@")[0]


def test_report_flags_setups_with_several_conditions(tmp_path):
    a, b = "a" * 64, "b" * 64
    run = _write_run(tmp_path, [_trial("s", "t", "pass", cond=a), _trial("s", "t", "fail", cond=b)],
                     {"x": _cond("s", a), "y": _cond("s", b)})
    data = report.build([run])
    assert set(data["sections"]["private"]) == {"s@aaaaaaaa", "s@bbbbbbbb"}
    assert "s ran under 2 different conditions; rows are separate" in data["disclosures"]
