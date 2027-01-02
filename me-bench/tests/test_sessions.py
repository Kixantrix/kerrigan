"""ME-015: AC-ME-013 (session_mining) on synthetic Copilot, Copilot-store and Claude Code logs."""

import json

import pytest
from conftest import TEST_CMD
from session_fixtures import EMAIL, GH_TOKEN, PASSWORD, SEEDED, TERM, build

from mebench import cli, executors, redact, report, runner, session_mine, sessions, tasks


@pytest.fixture
def logs(tmp_path):
    return build(tmp_path)


def approvals():
    data = session_mine.load_approvals(None)
    data["sessions"].update({"copilot-cli:11111111-aaaa": "approved", "copilot-cli:22222222-bbbb": "approved",
                             "copilot-cli:33333333-cccc": "rejected", "claude-code:cc-rubric": "approved",
                             "copilot-store:44444444-dddd": "approved"})
    data["extra_terms"] = [TERM]
    return data


def discover(logs):
    return list(sessions.discover([logs["copilot"]], [logs["claude"]], [logs["store"]]))


def test_parsers_normalise_all_three_sources(logs):
    found = {session_mine.key(s): s for s in discover(logs)}
    assert set(found) == {"copilot-cli:11111111-aaaa", "copilot-cli:22222222-bbbb", "copilot-cli:33333333-cccc",
                          "claude-code:cc-rubric", "claude-code:cc-unapproved", "copilot-store:44444444-dddd"}
    cp = found["copilot-cli:11111111-aaaa"]
    assert cp.repo == "acme/calc" and cp.commits == [logs["sha"][:7]] and cp.completed
    assert cp.files == ["calc/ops.py", "tests/test_multiply.py", "README.md"]  # + store's session_files
    assert cp.usage == {"input_tokens": 9000, "output_tokens": 400, "cached_input_tokens": 6000}
    cc = found["claude-code:cc-rubric"]
    assert [t.role for t in cc.turns] == ["user", "assistant", "user", "assistant", "user"]  # thinking & sidechain dropped
    assert cc.usage == {"input_tokens": 4200, "output_tokens": 600, "cached_input_tokens": 4000}  # m1 counted once
    assert found["copilot-cli:22222222-bbbb"].aborted


def test_session_mining(logs, tmp_path):
    out = tmp_path / "out"
    cfg = session_mine.SessionMineConfig(out=out, approvals=approvals(), test_cmd=TEST_CMD, held_out=0.0)
    result = session_mine.mine_sessions(discover(logs), cfg, executors.HostExecutor())
    by_key = {e["key"]: e for e in result["sessions"]}
    assert result["skipped_unapproved"] == 2  # one rejected, one never approved
    assert {k: (e["class"], e["work_type"]) for k, e in by_key.items()} == {
        "copilot-cli:11111111-aaaa": ("verifiable", "implement"),
        "copilot-cli:22222222-bbbb": ("replay", "research"),
        "claude-code:cc-rubric": ("rubric", "plan"),
        "copilot-store:44444444-dddd": ("rubric", "fix")}
    assert by_key["copilot-store:44444444-dddd"]["reason"] == "commit not available on this machine"

    # verifiable: a real Harbor task that passed the mechanical gate, instruction from the (redacted) session
    task = out / by_key["copilot-cli:11111111-aaaa"]["output"]
    meta = tasks.load_task(task)
    assert meta["source"] == "session" and meta["provenance"]["session"] == "copilot-cli:11111111-aaaa"
    assert by_key["copilot-cli:11111111-aaaa"]["mechanical"]["passed"]
    assert "<redacted:github-token>" in (task / "instruction.md").read_text()
    assert json.loads((task / "user" / "script.json").read_text())[0]["message"] == "great, thanks"

    # rubric: criteria from the request and the user's correction; disclosed as judge-graded
    rub = out / by_key["claude-code:cc-rubric"]["output"]
    data = json.loads((rub / "rubric.json").read_text())
    assert data["grading"] == "judge-panel" and "judge-graded" in data["disclosure"]
    assert [c["source"] for c in data["criteria"]] == ["request", "correction", "outcome"]
    assert data["criteria"][1]["text"] == "Also mention rollback steps"
    assert "Rollback" in data["reference"]["final_answer"]
    assert tasks.load_task(rub)["kind"] == "rubric"
    assert "/Users/<user>/src/dash" in (rub / "instruction.md").read_text()

    # replay: profiling only
    rep = json.loads((out / by_key["copilot-cli:22222222-bbbb"]["output"]).read_text())
    assert rep["graded"] is False and rep["reason"] == "session aborted" and rep["profile"]["tools"] == {"web_fetch": 1}

    # the work-type mix of approved sessions
    mix = json.loads((out / "mix.json").read_text())
    assert mix["shares"] == {"fix": 0.25, "implement": 0.25, "plan": 0.25, "research": 0.25}
    assert mix["by_class"] == {"replay": 1, "rubric": 2, "verifiable": 1}

    # nothing seeded leaks into any output; unapproved sessions leave no trace
    for path in out.rglob("*"):
        if path.is_file() and path.suffix != ".gz":
            text = path.read_text(errors="replace")
            for secret in SEEDED:
                assert secret not in text, (secret, path)
            assert "33333333" not in text and "payroll" not in text and "notes app" not in text
    assert by_key["copilot-cli:22222222-bbbb"]["redactions"] == {"ip-address": 1, "aws-access-key": 1,
                                                                 "home-user": 1, "term": 1}


def test_list_is_a_redacted_dry_run(logs, tmp_path, capsys):
    out = tmp_path / "never"
    assert cli.main(["sessions", "list", "--copilot", str(logs["copilot"]), "--claude", str(logs["claude"]),
                     "--store", str(logs["store"])]) == 0
    text = capsys.readouterr().out
    assert text.startswith("DRY RUN") and "6 session(s)" in text and "pending" in text
    for secret in (GH_TOKEN, EMAIL, PASSWORD):
        assert secret not in text
    assert not out.exists()


def test_cli_approve_then_mine_only_approved(logs, tmp_path, capsys):
    file = tmp_path / "approvals.json"
    assert cli.main(["sessions", "approve", "claude-code:cc-rubric", "--approvals", str(file),
                     "--redact-term", TERM]) == 0
    assert cli.main(["sessions", "mine", "--claude", str(logs["claude"]), "--copilot", str(logs["copilot"]),
                     "--approvals", str(file), "--out", str(tmp_path / "o"), "--executor", "host-unsafe"]) == 0
    text = capsys.readouterr().out
    assert "1 approved session(s) mined, 4 unapproved skipped" in text
    assert cli.main(["sessions", "approve", "--source", "copilot-cli", "--approvals", str(file)]) == 0
    assert json.loads(file.read_text())["sources"] == {"copilot-cli": True}
    with pytest.raises(SystemExit, match="name at least one source"):
        cli.main(["sessions", "mine", "--approvals", str(file)])


def test_simulated_user_replays_follow_ups(logs):
    cc = next(s for s in discover(logs) if s.id == "cc-rubric")
    script = session_mine.user_script(cc)
    assert [(s["trigger"], s["message"]) for s in script] == [("correction", "Also mention rollback steps"),
                                                              ("continuation", "Looks good")]
    user = session_mine.SimulatedUser(script)
    assert user.reply("Here is the plan") == "Also mention rollback steps"
    assert user.reply("Updated plan") == "Looks good" and user.done
    assert user.reply("anything else?") is None
    assert "2. (continuation) Looks good" in session_mine.persona(cc, script)


@pytest.mark.parametrize("text,kind", [
    ("token=" + "x" * 12, "assigned-secret"), ("sk-ant-" + "a" * 30, "anthropic-key"),
    ("Authorization: Bearer " + "b" * 30, "bearer"), ("postgres://app:s3cretpw@db/x", "url-password"),
    ("-----BEGIN RSA PRIVATE KEY-----\nabc\n-----END RSA PRIVATE KEY-----", "private-key"),
    ("call +1 425 555 0100", "phone"), ("C:\\Users\\mike\\repo", "windows-user")])
def test_redaction_patterns(text, kind):
    r = redact.Redactor()
    out = r.text(text)
    assert r.counts[kind] >= 1 and out != text


def test_localhost_and_plain_code_survive_redaction():
    r = redact.Redactor()
    text = "curl http://127.0.0.1:8090/v1 && pytest -q tests/test_x.py"
    assert r.text(text) == text and not r.counts


def test_rubric_tasks_load_as_judge_graded(logs, tmp_path):
    out = tmp_path / "out"
    session_mine.mine_sessions(discover(logs), session_mine.SessionMineConfig(
        out=out, approvals=approvals(), test_cmd=TEST_CMD), executors.HostExecutor())
    runnable, skipped = runner.load_tasks(sorted((out / "rubric").iterdir()), False)
    assert skipped == [] and {t["kind"] for t in runnable} == {"rubric"}
    assert all(t["admission"] == "judge-graded rubric (not admission-reviewed)" for t in runnable)


def test_report_is_weighted_by_the_work_mix():
    rep = {"work_types": {"implement": {"a@1": {"trials": 4, "passes": 4}, "b@2": {"trials": 4, "passes": 2}},
                          "plan": {"a@1": {"trials": 2, "passes": 0}, "b@2": {"trials": 2, "passes": 2}}}}
    mix = {"shares": {"implement": 0.25, "plan": 0.5, "research": 0.25}}
    w = report.weighted(rep, mix)
    assert w["a@1"] == {"pass_rate": pytest.approx(1 / 3, abs=1e-4), "coverage": 0.75, "missing": ["research"]}
    assert w["b@2"]["pass_rate"] == pytest.approx((0.25 * 0.5 + 0.5 * 1) / 0.75, abs=1e-4)


def test_summary_is_aggregate_only_and_exclusions_are_never_opened(logs, tmp_path, capsys):
    import os
    (logs["copilot"] / "22222222-bbbb" / "files").mkdir()
    (logs["copilot"] / "22222222-bbbb" / "files" / "secret.txt").write_text(GH_TOKEN)
    excluded = logs["copilot"] / "33333333-cccc"
    os.chmod(excluded / "events.jsonl", 0)  # opening it would raise
    (logs["copilot"] / "11111111-aaaa" / "events.jsonl").open("a").write("{not json\n")
    try:
        assert cli.main(["sessions", "list", "--summary", "--copilot", str(logs["copilot"]),
                         "--store", str(logs["store"]), "--exclude", "33333333-cccc",
                         "--summary-out", str(tmp_path / "s.json")]) == 0
    finally:
        os.chmod(excluded / "events.jsonl", 0o644)
    out = capsys.readouterr().out
    data = json.loads(out)
    assert data["dry_run"] and data["sessions"] == 3
    assert data["by_source"] == {"copilot-cli": 2, "copilot-store": 1}
    assert data["by_class"] == {"replay": 1, "rubric": 1, "verifiable": 1}
    assert data["parse_errors"]["bad_lines"] == 1 and data["redactions"]["github-token"] == 1
    for secret in SEEDED + ["Add multiply", "caching build artifacts", "33333333"]:
        assert secret not in out


def test_episodes_split_on_new_requests_and_commits():
    from mebench.sessions import Session, Turn
    t = lambda role, text="", **kw: Turn(role, text, **kw)  # noqa: E731
    s = Session("copilot-cli", "S", "p", turns=[
        t("user", "Add multiply(a, b) to calc/ops.py and write a test for it please"),
        t("assistant", "Done."),
        t("user", "also handle floats"),                      # correction: same episode
        t("tool", tool="bash", args={"command": "git commit -am x"}, result="[main abc1234] x", success=True),
        t("user", "ok"),                                        # after a commit: new episode
        t("assistant", "Anything else?"),
        t("user", "Now research which caching service we should use for CI builds"),  # answers a question: same
        t("assistant", "Here are the options ..."),
        t("user", "Write the deployment runbook for the staging cluster from scratch"),  # new request
        t("assistant", "Runbook written."),
    ], completed=True, aborted=False)
    episodes = session_mine.split_episodes(s)
    assert [e.id for e in episodes] == ["S#e1", "S#e2", "S#e3"]
    assert [len(e.user_messages) for e in episodes] == [2, 2, 1]
    s.turns[8].delivery = "steering"  # mid-turn steering never starts an episode
    assert len(session_mine.split_episodes(s)) == 2
    s.turns[8].delivery, s.turns[8].origin = None, "agent"
    s.turns[6].origin = "agent"  # agent-delegated requests always start one
    assert len(session_mine.split_episodes(s)) == 4
    s.turns[8].origin = "autopilot"
    assert session_mine.origin(session_mine.split_episodes(s)[-1]) == "agent"
    assert episodes[0].commits == ["abc1234"] and episodes[1].commits == []
    assert episodes[-1].completed and episodes[0].completed is None
    approvals = session_mine.load_approvals(None)
    approvals["sessions"]["copilot-cli:S"] = "approved"
    assert all(session_mine.approved(e, approvals) for e in episodes)
    approvals["sessions"]["copilot-cli:S#e2"] = "rejected"
    assert [session_mine.approved(e, approvals) for e in episodes] == [True, False, True]


def test_episode_summary_and_app_metadata(logs, tmp_path, capsys):
    import sqlite3
    db = tmp_path / "data.db"
    c = sqlite3.connect(db)
    c.execute("CREATE TABLE sessions (id TEXT, model TEXT, session_type TEXT, execution_location TEXT, "
              "total_input_tokens INT, total_output_tokens INT, total_cached_tokens INT, total_nano_aiu INT, title TEXT)")
    c.executemany("INSERT INTO sessions VALUES (?,?,?,?,?,?,?,?,?)", [
        ("22222222-bbbb", "model-y", "project", "local", 500, 50, 100, 7, "secret title"),
        ("remote-1", "m", "project", '{"kind":"remote"}', 1, 1, 0, 0, "x")])
    c.commit()
    assert cli.main(["sessions", "list", "--summary", "--episodes", "--copilot", str(logs["copilot"]),
                     "--app-db", str(db)]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["app_metadata"] == {"app_sessions": 2, "without_local_transcript": 1, "remote": 1}
    assert data["sessions_split"] == 3 and data["sessions"] >= 3
    replay = next(s for s in sessions.discover([logs["copilot"]], app_dbs=[db]) if s.id == "22222222-bbbb")
    assert replay.usage["nano_aiu"] == 7 and "model-y" in replay.models


def test_assumed_prices_are_labelled(tmp_path):
    from test_energy_roi import ECON
    from test_run_parts import _cond, _trial, _write_run
    from mebench import config as cfgmod
    local = "l" * 64
    run = _write_run(tmp_path, [_trial("local", "t", "pass", cond=local, cost=None)], {"local": _cond("local", local)})
    prof = cfgmod.validate({
        "version": 1, "profile": {"name": "a"},
        "hardware": [{"id": "box", "kind": "local", "economics": {**ECON, "assumed": True, "note": "user: $4k each"}}],
        "endpoints": [{"id": "e", "kind": "local", "api": "openai-compatible", "base_url": "http://127.0.0.1:1/v1",
                       "hardware": "box", "runtime": {"name": "llama.cpp"}}],
        "harnesses": [{"id": "h", "runner": "harbor", "agent": "a"}],
        "setups": [{"id": "local", "model": "q", "endpoint": "e", "harness": "h", "recipe": {"id": "r", "base_model": "q"},
                    "price": {"mode": "hardware"}}]})
    md = report.markdown(report.build([run], profile=prof))
    assert "box (assumed prices)" in md and "Assumptions (not measured or invoiced): box: user: $4k each" in md


def test_image_attachment_mode_counts_per_repo_and_month_only(tmp_path, capsys):
    import os
    from session_fixtures import _claude, _events
    root = tmp_path / "state"
    def session(name, repo, attachments, when="2026-11-03T09:00:00Z"):
        (root / name).mkdir(parents=True)
        _events(root / name / "events.jsonl", [
            ("session.start", {"sessionId": name, "startTime": when, "context": {"repository": repo}}),
            ("user.message", {"content": "fix the switch, see screenshot SECRET-TEXT", "attachments": attachments}),
            ("assistant.message", {"content": "done"})])
    session("s1", "owner/airball-dvr", [{"type": "file", "path": "/Users/me/Desktop/shot.PNG"},
                                        {"type": "image", "mimeType": "image/jpeg", "displayName": "x"}])
    session("s2", "owner/airball-dvr", [{"type": "blob", "mimeType": "image/png"}], when="2026-12-09T09:00:00Z")
    session("s3", "owner/kerrigan", [{"type": "file", "path": "/repo/notes.md"}])
    for skipped in ("a45ee9a4-0000", "aedc6f27-1111"):
        session(skipped, "owner/secret-ops", [{"type": "image", "mimeType": "image/png"}])
        os.chmod(root / skipped / "events.jsonl", 0)  # opening it would raise
    claude = tmp_path / "claude" / "proj"
    claude.mkdir(parents=True)
    _claude(claude / "c1.jsonl", [{"type": "user", "message": {"content": [
        {"type": "image", "source": {"type": "base64", "data": "AAAA"}}, {"type": "text", "text": "look"}]}}],
        session="c1", cwd="/repo")
    try:
        assert cli.main(["sessions", "list", "--image-attachments", "--copilot", str(root),
                         "--claude", str(tmp_path / "claude")]) == 0
    finally:
        for skipped in ("a45ee9a4-0000", "aedc6f27-1111"):
            os.chmod(root / skipped / "events.jsonl", 0o644)
    out = capsys.readouterr().out
    data = json.loads(out)
    assert data["sessions_with_images"] == 3 and data["image_attachments"] == 4
    rows = {(r["repo"], r["month"]): (r["sessions_with_images"], r["image_attachments"]) for r in data["by_repo_month"]}
    assert rows[("owner/airball-dvr", "2026-11")] == (1, 2) and rows[("owner/airball-dvr", "2026-12")] == (1, 1)
    assert ("owner/kerrigan", "2026-11") not in rows and data["attachment_types"]["file"] == 2
    for leaked in ("SECRET-TEXT", "shot.PNG", "/Users/me", "notes.md", "AAAA", "secret-ops", "0000", "1111"):
        assert leaked not in out
