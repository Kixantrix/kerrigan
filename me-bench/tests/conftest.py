"""Shared fixtures: a tiny git repo with merged PRs of every interesting shape."""

import subprocess
import sys
from pathlib import Path

import pytest

TEST_CMD = f"{sys.executable} -m pytest -q -p no:cacheprovider {{tests}}"

OPS = '''def add(a, b):
    return a + b
'''


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com",
                           "-c", "commit.gpgsign=false", *args], cwd=repo, check=True,
                          capture_output=True, text=True).stdout


def _write(repo: Path, files: dict[str, str]) -> None:
    for path, text in files.items():
        target = repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)


def _commit(repo: Path, message: str, files: dict[str, str]) -> str:
    _write(repo, files)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", message)
    return _git(repo, "rev-parse", "HEAD").strip()


@pytest.fixture
def fixture_repo(tmp_path) -> Path:
    """History (oldest first), each squash-merged as '<title> (#N)' unless noted:

    #1 feat: add multiply       source + new test          -> good task
    #2 docs: readme              docs only                  -> no_test_change
    #3 test: cover add           tests only                 -> no_source_change
    #4 refactor: tidy add        source + test that already passes at base -> base_passes
    #5 feat: divide              source + test failing even with the change -> oracle_fails
    (no PR) chore: local tweak   source + test, no PR number -> skipped
    #6 merge commit (--no-ff)    fix: subtract              -> good task via merge commit
    """
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    _commit(repo, "initial", {"calc/__init__.py": "", "calc/ops.py": OPS, "README.md": "calc\n",
                              "tests/test_ops.py": "from calc.ops import add\n\n\ndef test_add():\n"
                                                   "    assert add(1, 2) == 3\n"})
    _commit(repo, "feat: add multiply (#1)\n\nAdd `multiply(a, b)` returning the product.", {
        "calc/ops.py": OPS + "\n\ndef multiply(a, b):\n    return a * b\n",
        "tests/test_multiply.py": "from calc.ops import multiply\n\n\ndef test_multiply():\n"
                                  "    assert multiply(3, 4) == 12\n"})
    _commit(repo, "docs: readme (#2)", {"README.md": "calc: tiny arithmetic\n"})
    _commit(repo, "test: cover add (#3)", {"tests/test_ops.py": "from calc.ops import add\n\n\ndef test_add():\n"
                                                                "    assert add(1, 2) == 3\n    assert add(0, 0) == 0\n"})
    _commit(repo, "refactor: tidy add (#4)", {
        "calc/ops.py": (repo / "calc/ops.py").read_text().replace("return a + b", "return b + a"),
        "tests/test_add_commutes.py": "from calc.ops import add\n\n\ndef test_commutes():\n"
                                      "    assert add(2, 5) == add(5, 2)\n"})
    _commit(repo, "feat: divide (#5)", {
        "calc/ops.py": (repo / "calc/ops.py").read_text() + "\n\ndef divide(a, b):\n    return a / b\n",
        "tests/test_divide.py": "from calc.ops import divide\n\n\ndef test_divide():\n"
                                "    assert divide(1, 0) == 0\n"})
    _commit(repo, "chore: local tweak", {
        "calc/ops.py": (repo / "calc/ops.py").read_text() + "\n\ndef neg(a):\n    return -a\n",
        "tests/test_neg.py": "from calc.ops import neg\n\n\ndef test_neg():\n    assert neg(2) == -2\n"})
    _git(repo, "checkout", "-q", "-b", "feature/subtract")
    _commit(repo, "wip subtract", {
        "calc/ops.py": (repo / "calc/ops.py").read_text() + "\n\ndef subtract(a, b):\n    return a - b\n"})
    _commit(repo, "tests for subtract", {
        "tests/test_subtract.py": "from calc.ops import subtract\n\n\ndef test_subtract():\n"
                                  "    assert subtract(2, 5) == -3\n"})
    _git(repo, "checkout", "-q", "main")
    _git(repo, "merge", "-q", "--no-ff", "feature/subtract", "-m",
         "Merge pull request #6 from someone/feature/subtract\n\nfix: subtract handles negatives\n\n"
         "`subtract(a, b)` must return `a - b`, including negative results.")
    return repo
