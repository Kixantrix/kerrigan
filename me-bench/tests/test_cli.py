import json
import sys

import pytest

from mebench import cli


def test_init_writes_a_valid_profile_and_refuses_to_overwrite(tmp_path, capsys):
    target = tmp_path / "setups.yaml"
    assert cli.main(["init", str(target)]) == 0
    assert cli.main(["validate", str(target)]) == 0
    assert "profile 'example-team'" in capsys.readouterr().out
    assert cli.main(["init", str(target)]) == 1
    assert cli.main(["init", str(target), "--force"]) == 0


def test_validate_reports_errors(tmp_path, capsys):
    bad = tmp_path / "setups.yaml"
    bad.write_text("version: 1\nprofile: {name: x}\n")
    assert cli.main(["validate", str(bad)]) == 1
    assert "'endpoints' is a required property" in capsys.readouterr().err




def test_mine_then_admit_from_the_cli(fixture_repo, tmp_path, capsys):
    from conftest import TEST_CMD

    out = tmp_path / "tasks"
    assert cli.main(["mine", str(fixture_repo), "--out", str(out), "--repo-name", "acme/calc",
                     "--test-cmd", TEST_CMD, "--executor", "host-unsafe", "--held-out", "0"]) == 0
    text = capsys.readouterr()
    assert "2 emitted, 4 rejected, 0 errors" in text.out and "host-unsafe runs repository code" in text.err
    assert cli.main(["admit", str(out), "--no-models", "--no-lint", "--executor", "host-unsafe"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines == ["provisional             acme/calc-pr1  need audits from 2 model families, have 0",
                     "provisional             acme/calc-pr6  need audits from 2 model families, have 0"]


FAKE_HARBOR = '''#!{python}
"""Fake `harbor run`: one model call through --base-url, then a real-schema TrialResult."""
import json, sys, urllib.request
from pathlib import Path
args = sys.argv[1:]
get = lambda flag: args[args.index(flag) + 1] if flag in args else None
assert args[0] == "run"
req = urllib.request.Request(get("--base-url") + "/chat/completions", method="POST",
                             data=json.dumps({{"model": get("-m"), "messages": []}}).encode(),
                             headers={{"Content-Type": "application/json"}})
urllib.request.urlopen(req, timeout=10).read()
trial = Path(get("-o")) / get("--job-name") / "trial-1"
trial.mkdir(parents=True)
result = json.loads(Path({fixture!r}).read_text())
result["config"]["agent"]["model_name"] = get("-m")
(trial / "result.json").write_text(json.dumps(result))
'''


def test_run_and_report_from_the_cli(tmp_path, fake_endpoint, fixtures_dir, capsys):
    import yaml
    from test_runner import admitted

    endpoint = fake_endpoint(timings=True)
    harbor = tmp_path / "harbor"
    harbor.write_text(FAKE_HARBOR.format(python=sys.executable, fixture=str(fixtures_dir / "harbor" / "pass.json")))
    harbor.chmod(0o755)
    store = tmp_path / "store"
    store.mkdir()
    admitted(store, "area")
    profile = {"version": 1, "profile": {"name": "cli"},
               "hardware": [{"id": "box", "kind": "local", "exclusive": False}],
               "endpoints": [{"id": "box-llama", "kind": "local", "api": "openai-compatible", "base_url": endpoint.url,
                              "hardware": "box", "runtime": {"name": "llama.cpp"}}],
               "harnesses": [{"id": "cc", "runner": "harbor", "agent": "claude-code"}],
               "setups": [{"id": "qwen", "model": "qwen4", "endpoint": "box-llama", "harness": "cc",
                           "recipe": {"id": "q4", "base_model": "Qwen/Qwen4"}}]}
    (tmp_path / "setups.yaml").write_text(yaml.safe_dump(profile))
    assert cli.main(["run", str(store), "--setups", str(tmp_path / "setups.yaml"), "--results", str(tmp_path / "res"),
                     "--run-id", "demo", "--harbor", str(harbor), "--jobs-dir", str(tmp_path / "jobs"),
                     "--meter-bind", "127.0.0.1"]) == 0
    assert "1 trial(s) run, 0 resumed" in capsys.readouterr().out
    assert endpoint.requests[0]["body"]["model"] == "openai/qwen4"
    assert cli.main(["report", str(tmp_path / "res" / "demo"), "--out", str(tmp_path / "report.md")]) == 0
    md = (tmp_path / "report.md").read_text()
    assert "| qwen@" in md and "| 100% |" in md and "| 50.0 |" in md  # decode tok/s from server timings
    assert json.loads((tmp_path / "report.json").read_text())["sections"]["private"]
