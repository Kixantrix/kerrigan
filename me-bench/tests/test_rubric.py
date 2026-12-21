"""Rubric runner (judge-graded, disclosed) and the Copilot CLI judge client."""

import json
import sys

import pytest
from conftest import TEST_CMD
from session_fixtures import build
from test_ratelimit import limiter
from test_runner import config_for, env, profile, trials  # noqa: F401 (env is a fixture)

from mebench import config, executors, models, report, rubric, runner, session_mine, sessions


class Panelist:
    """Scripted judge: marks every criterion met unless its id is in ``unmet``."""

    def __init__(self, unmet=(), raw=None):
        self.model, self.unmet, self.raw, self.payloads = "judge", set(unmet), raw, []

    def complete(self, messages):
        payload = json.loads(messages[1]["content"])
        self.payloads.append(payload)
        if self.raw is not None:
            return self.raw
        return json.dumps({"criteria": {c["id"]: {"met": c["id"] not in self.unmet, "why": "x"}
                                        for c in payload["criteria"]}})


@pytest.fixture
def rubric_env(env, tmp_path):  # noqa: F811
    (tmp_path / "logs").mkdir()
    logs = build(tmp_path / "logs")
    approvals = session_mine.load_approvals(None)
    approvals["sessions"]["claude-code:cc-rubric"] = "approved"
    out = tmp_path / "mined"
    session_mine.mine_sessions(list(sessions.discover([], [logs["claude"]], [])),
                               session_mine.SessionMineConfig(out=out, approvals=approvals, test_cmd=TEST_CMD),
                               executors.HostExecutor())
    env["store"] = out / "rubric"
    prof = profile(env["cloud"].url, env["local"].url)
    for setup, family in zip(prof["setups"], ("bigco", "qwen")):
        setup["family"] = family
    return env, config.validate(prof)


def backend(prof, *judges, families=("anthropic", "openai"), **kwargs):
    return rubric.RubricBackend(
        judges=[rubric.Judge(f"j{i}", fam, j) for i, (j, fam) in enumerate(zip(judges, families))],
        client_for=lambda setup, endpoint, base_url: models.client_for(setup, prof, base_url=base_url), **kwargs)


def run(env, prof, back, **kwargs):
    cfg = config_for(env, prof, None, **kwargs)
    cfg.backends = {"rubric": back}
    return runner.run(cfg)


def test_rubric_tasks_are_answered_and_graded_by_the_panel(rubric_env):
    env, prof = rubric_env
    a, b = Panelist(), Panelist()
    run(env, prof, backend(prof, a, b))
    recs = {r["setup"]: r for r in trials(env)}
    assert set(recs) == {"cloud-model", "local-qwen"}
    local = recs["local-qwen"]
    assert local["grading"] == "judge-panel" and local["turns"] == 3  # request + 2 simulated follow-ups
    assert local["outcome"] == "pass" and local["reward"] == 1.0 and local["judge_agreement"] == 1.0
    assert local["meter"]["requests"] == 3 and local["admission"] == "judge-graded rubric (not admission-reviewed)"
    seen = a.payloads[0]
    assert [m["role"] for m in seen["conversation"]] == ["user", "assistant", "user", "assistant", "user"]
    assert seen["conversation"][2]["content"] == "Also mention rollback steps"
    assert json.loads(open(local["artifacts"]["rubric_transcript"]).read())["messages"][0]["role"] == "user"
    data = report.build([env["tmp"] / "results" / "r1"])
    assert "rubric" in data["sections"] and "private" not in data["sections"]
    assert "Judge-graded rubric tasks" in report.markdown(data)


def test_majority_unmet_fails_the_trial(rubric_env):
    env, prof = rubric_env
    run(env, prof, backend(prof, Panelist(unmet={"c2"}), Panelist(unmet={"c2"}), Panelist(),
                           families=("anthropic", "openai", "google")))
    rec = trials(env)[0]
    assert rec["outcome"] == "fail" and rec["reward"] == pytest.approx(2 / 3, abs=1e-4)
    assert rec["criteria_met"] == {"c1": True, "c2": False, "c3": True}


def test_a_split_panel_does_not_meet_a_criterion(rubric_env):
    env, prof = rubric_env
    run(env, prof, backend(prof, Panelist(), Panelist(unmet={"c2"})), setups=["cloud-model"])
    rec = trials(env)[0]
    assert rec["criteria_met"]["c2"] is False and rec["outcome"] == "fail"
    assert rec["judge_agreement"] == pytest.approx(2 / 3, abs=1e-4)


def test_judges_from_the_setups_own_family_are_excluded(rubric_env):
    env, prof = rubric_env
    run(env, prof, backend(prof, Panelist(), Panelist(), families=("qwen", "openai")), setups=["local-qwen"])
    rec = trials(env)[0]
    assert rec["outcome"] == "error" and "other than qwen" in rec["error"]


def test_invalid_verdicts_leave_the_trial_ungraded(rubric_env):
    env, prof = rubric_env
    run(env, prof, backend(prof, Panelist(), Panelist(raw='{"criteria": {"c1": {"met": "yes"}}}')),
        setups=["cloud-model"])
    rec = trials(env)[0]
    assert rec["outcome"] == "error" and "too few valid judge verdicts" in rec["error"]


class RateLimitedJudge:
    model = "rl"

    def complete(self, messages):
        raise models.RateLimited("HTTP 429 Too Many Requests")


def test_rate_limited_judges_defer_the_run_and_resume_later(rubric_env):
    env, prof = rubric_env
    lim, clock = limiter()
    limited = backend(prof, models.LimitedClient(Panelist(), lim), models.LimitedClient(RateLimitedJudge(), lim))
    meta = run(env, prof, limited)
    assert trials(env) == []
    assert "judges rate limited" in meta["summary"]["stopped"] and meta["summary"]["not_run_deferred"] == 2
    assert clock.slept == [30.0, 120.0, 300.0, 600.0, 900.0]  # spacing after judge 1, then the 429 backoff
    run(env, prof, backend(prof, Panelist(), Panelist()))
    assert len(trials(env)) == 2


FAKE_COPILOT = """#!{python}
import json, os, sys
open({log!r}, "a").write(json.dumps({{"argv": sys.argv[1:], "cwd": os.getcwd(), "files": os.listdir(".")}}) + "\\n")
mode = {mode!r}
if mode == "429":
    sys.stderr.write("Error: request failed: 429 Too Many Requests\\n"); sys.exit(1)
if mode == "empty":
    sys.exit(0)
print('{{"findings": [], "admit": true}}')
"""


def fake_copilot(tmp_path, mode="ok"):
    script = tmp_path / f"copilot-{mode}"
    log = tmp_path / f"copilot-{mode}.log"
    script.write_text(FAKE_COPILOT.format(python=sys.executable, log=str(log), mode=mode))
    script.chmod(0o755)
    return str(script), log


def test_copilot_cli_client_runs_toolless_in_an_empty_directory(tmp_path):
    binary, log = fake_copilot(tmp_path)
    client = models.CopilotCLIClient("claude-sonnet-5.5", binary=binary)
    reply = client.complete([{"role": "system", "content": "Audit"}, {"role": "user", "content": "payload"}])
    assert json.loads(reply) == {"findings": [], "admit": True}
    call = json.loads(log.read_text())
    argv = call["argv"]
    assert argv[0] == "-p" and "## INSTRUCTIONS\nAudit" in argv[1] and "## USER\npayload" in argv[1]
    for flag in ("-s", "--available-tools=", "--no-ask-user", "--no-custom-instructions", "--disable-builtin-mcps",
                 "--no-auto-update", "--log-level=none"):
        assert flag in argv
    assert argv[argv.index("--model") + 1] == "claude-sonnet-5.5"
    assert call["files"] == [] and "mebench-judge-" in call["cwd"]


def test_copilot_rate_limits_feed_the_shared_backoff(tmp_path):
    binary, log = fake_copilot(tmp_path, "429")
    lim, clock = limiter()
    client = models.LimitedClient(models.CopilotCLIClient("m", binary=binary), lim)
    with pytest.raises(models.Deferred):
        client.complete([{"role": "user", "content": "x"}])
    assert clock.slept == [120.0, 300.0, 600.0, 900.0] and len(log.read_text().splitlines()) == 5


def test_copilot_empty_or_missing_is_an_error(tmp_path):
    binary, _ = fake_copilot(tmp_path, "empty")
    with pytest.raises(RuntimeError, match="empty response"):
        models.CopilotCLIClient("m", binary=binary).complete([{"role": "user", "content": "x"}])
    with pytest.raises(RuntimeError, match="Copilot CLI not found"):
        models.CopilotCLIClient("m", binary=str(tmp_path / "none")).complete([{"role": "user", "content": "x"}])


def test_copilot_profiles_get_auditors(tmp_path):
    from mebench import admit
    from test_admit import make_task
    binary, log = fake_copilot(tmp_path)
    prof = {"endpoints": [{"id": "copilot", "kind": "cloud", "api": "copilot", "cli": binary}]}
    auditors = [admit.Auditor(sid, fam, models.client_for({"endpoint": "copilot", "model": m}, prof))
                for sid, fam, m in (("a", "anthropic", "claude-sonnet-5.5"), ("b", "openai", "gpt-6.1-sol"))]
    store = tmp_path / "store"
    store.mkdir()
    from test_admit import ScriptedExecutor
    receipt = admit.admit_task(make_task(store, "t", "Write area."),
                               admit.AdmitConfig(executor=ScriptedExecutor(), auditors=auditors))
    assert receipt["decision"]["state"] == "admitted" and len(log.read_text().splitlines()) == 2
