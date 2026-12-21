"""AC-ME-002 (mine_emits_admitted_tasks): every emitted task fails at base and passes with the real change;
everything else is rejected with a reason. Runs the real scripts with the host executor on a trusted fixture."""

import json
import tarfile

import pytest
from conftest import TEST_CMD

from mebench import executors, harbor_task, mine, receipts, tasks


@pytest.fixture
def mined(fixture_repo, tmp_path):
    cfg = mine.MineConfig(repo=fixture_repo, out=tmp_path / "tasks", repo_name="acme/calc", test_cmd=TEST_CMD,
                          held_out=0.0)
    return cfg, mine.mine(cfg, executors.HostExecutor())


def test_mine_emits_admitted_tasks_and_rejects_the_rest_with_reasons(mined):
    cfg, report = mined
    assert sorted(r["pr"] for r in report["emitted"]) == [1, 6]
    assert {r["pr"]: r["reason"] for r in report["rejected"]} == {
        2: "no_test_change", 3: "no_source_change", 4: "base_passes", 5: "oracle_fails"}
    assert report["errors"] == []
    assert all(r["pr"] is not None for r in report["rejected"] + report["emitted"])  # no-PR commit skipped
    for emitted in report["emitted"]:
        task = cfg.out / emitted["dir"]
        gate = receipts.current(task)["mechanical"]
        assert gate["passed"] and gate["base"]["reward"] == 0.0
        assert [t["reward"] for t in gate["oracle"]] == [1.0, 1.0]
    assert json.loads((cfg.out / "mining-report.json").read_text())["emitted"]
    assert not (cfg.out / ".staging").exists()


def test_emitted_task_is_a_harbor_task_with_hidden_tests(mined):
    cfg, _ = mined
    task = cfg.out / "calc-pr1"
    toml = harbor_task.read_toml(task)
    assert toml["schema_version"] == "1.4"
    assert toml["task"]["name"] == "acme/calc-pr1"
    assert toml["verifier"]["network_mode"] == "no-network"
    meta = tasks.load_task(task)
    assert meta["work_type"] == "implement" and meta["source"] == "mined"
    assert meta["provenance"]["pull_request"] == "acme/calc#1"
    assert "multiply" in (task / "instruction.md").read_text()
    with tarfile.open(task / "environment" / "repo.tar.gz") as tar:
        visible = set(tar.getnames())
    assert "tests/test_multiply.py" not in visible and "calc/ops.py" in visible
    assert (task / "tests" / "files" / "tests" / "test_multiply.py").exists()
    assert "def multiply" in (task / "solution" / "solution.patch").read_text()
    assert "ADD repo.tar.gz /app/" in (task / "environment" / "Dockerfile").read_text()
    assert json.loads((task / "tests" / "instance.json").read_text())["base_commit"]


def test_merge_commit_pr_uses_the_merged_title_and_work_type(mined):
    cfg, _ = mined
    task = cfg.out / "calc-pr6"
    assert (task / "instruction.md").read_text().startswith("# fix: subtract handles negatives")
    assert tasks.load_task(task)["work_type"] == "fix"


def test_task_content_is_deterministic(fixture_repo, tmp_path, mined):
    cfg, _ = mined
    again = mine.MineConfig(repo=fixture_repo, out=tmp_path / "again", repo_name="acme/calc", test_cmd=TEST_CMD,
                            held_out=0.0)
    mine.mine(again, executors.HostExecutor())
    for name in ("calc-pr1", "calc-pr6"):
        assert harbor_task.content_hash(cfg.out / name) == harbor_task.content_hash(again.out / name)


def test_split_is_stable_and_respects_the_held_out_fraction():
    names = [f"acme/repo-pr{i}" for i in range(400)]
    held = [mine.split_for(n, 0.25) for n in names]
    assert held == [mine.split_for(n, 0.25) for n in names]
    assert 0.18 < held.count("held-out") / len(held) < 0.32
    assert {mine.split_for(n, 0.0) for n in names} == {"dev"}


def test_too_large_and_max_tasks(fixture_repo, tmp_path):
    cfg = mine.MineConfig(repo=fixture_repo, out=tmp_path / "t", repo_name="acme/calc", test_cmd=TEST_CMD,
                          max_patch_lines=1)
    report = mine.mine(cfg, executors.HostExecutor())
    assert {r["reason"] for r in report["rejected"]} >= {"too_large"}
    cfg = mine.MineConfig(repo=fixture_repo, out=tmp_path / "u", repo_name="acme/calc", test_cmd=TEST_CMD,
                          max_tasks=1)
    assert len(mine.mine(cfg, executors.HostExecutor())["emitted"]) == 1


def test_environment_errors_are_reported_not_counted_as_rejections(fixture_repo, tmp_path):
    class Broken:
        name = "broken"

        def run(self, task_dir, agent):
            return executors.Trial(agent, None, 0.0, "docker daemon not running")

    cfg = mine.MineConfig(repo=fixture_repo, out=tmp_path / "t", repo_name="acme/calc", test_cmd=TEST_CMD)
    report = mine.mine(cfg, Broken())
    assert report["emitted"] == [] and len(report["errors"]) == 4
    assert {r["reason"] for r in report["rejected"]} == {"no_test_change", "no_source_change"}


@pytest.mark.parametrize("path,expected", [
    ("tests/test_x.py", True), ("pkg/foo_test.go", True), ("src/a.test.ts", True), ("src/__tests__/a.js", True),
    ("src/FooTest.java", True), ("calc/ops.py", False), ("docs/testing.md", False)])
def test_test_file_patterns(path, expected):
    assert mine.is_test(path, mine.TEST_PATTERNS) is expected


def test_prs_json_overrides_commit_text(fixture_repo, tmp_path):
    cfg = mine.MineConfig(repo=fixture_repo, out=tmp_path / "t", repo_name="acme/calc", test_cmd=TEST_CMD,
                          prs={1: {"number": 1, "title": "Support products", "body": "Body <!-- hidden -->text"}})
    mine.mine(cfg, executors.HostExecutor())
    text = (cfg.out / "calc-pr1" / "instruction.md").read_text()
    assert text.startswith("# Support products") and "hidden" not in text
