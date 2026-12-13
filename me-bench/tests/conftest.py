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
    return build_fixture_repo(tmp_path)


def build_fixture_repo(tmp_path: Path) -> Path:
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


# --- Fake model endpoints and agents (in-process, loopback only) ---------------------------------

import json  # noqa: E402
import threading  # noqa: E402
import urllib.request  # noqa: E402
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer  # noqa: E402


class FakeEndpoint:
    """OpenAI-compatible fake. ``timings=True`` mimics llama.cpp's per-response timings block."""

    def __init__(self, *, timings=False, cached=0):
        self.requests = []
        endpoint = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _send(self, status, body, ctype="application/json"):
                self.send_response(status)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                self._send(200, json.dumps({"data": [{"id": "fake"}]}).encode())

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                endpoint.requests.append({"path": self.path, "body": body,
                                          "auth": self.headers.get("Authorization")})
                usage = {"prompt_tokens": 1000, "completion_tokens": 50,
                         "prompt_tokens_details": {"cached_tokens": cached}}
                extra = {"timings": {"prompt_n": 1000, "prompt_ms": 500.0, "predicted_n": 50,
                                     "predicted_ms": 1000.0}} if timings else {}
                if body.get("stream"):
                    chunks = [{"choices": [{"delta": {"content": "ok"}}]},
                              {"choices": [], "usage": usage, **extra}]
                    payload = "".join(f"data: {json.dumps(c)}\n\n" for c in chunks) + "data: [DONE]\n\n"
                    self._send(200, payload.encode(), "text/event-stream")
                else:
                    self._send(200, json.dumps({"choices": [{"message": {"content": "ok"}}],
                                                "usage": usage, **extra}).encode())

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()

    @property
    def url(self):
        return f"http://127.0.0.1:{self.server.server_address[1]}/v1"

    def close(self):
        self.server.shutdown()
        self.server.server_close()


@pytest.fixture
def fake_endpoint():
    endpoints = []

    def make(**kwargs):
        endpoints.append(FakeEndpoint(**kwargs))
        return endpoints[-1]

    yield make
    for e in endpoints:
        e.close()


class FakeAgentBackend:
    """Stands in for ``harbor run``: makes real model calls to ``base_url`` (through the proxy), then
    returns a scripted outcome. ``script``: {(setup_id, task_dir_name): ["pass"|"fail"|"error", ...]}."""

    name = "fake-harbor"

    def __init__(self, script=None, default="pass", calls_per_trial=2, stream=False):
        self.script, self.default, self.calls, self.stream, self.runs = script or {}, default, calls_per_trial, stream, []

    def run(self, task_dir, setup, endpoint, harness, base_url, job):
        self.runs.append({"task": task_dir.name, "setup": setup["id"], "base_url": base_url, "job": job})
        for _ in range(self.calls):
            req = urllib.request.Request(base_url + "/chat/completions", method="POST",
                                         data=json.dumps({"model": setup["model"], "stream": self.stream,
                                                          "messages": [{"role": "user", "content": "hi"}]}).encode(),
                                         headers={"Content-Type": "application/json"})
            urllib.request.urlopen(req, timeout=10).read()
        queue = self.script.get((setup["id"], task_dir.name))
        outcome = queue.pop(0) if queue else self.default
        return {"outcome": outcome, "reward": None if outcome == "error" else float(outcome == "pass"),
                "error": "AgentTimeoutError" if outcome == "error" else None,
                "timings": {"total_s": 120.0, "agent_s": 100.0},
                "usage": {"input_tokens": None, "output_tokens": None, "cached_input_tokens": None,
                          "cost_usd": None, "source": "harbor"}}


@pytest.fixture
def fixtures_dir():
    return Path(__file__).parent / "fixtures"
