"""Synthetic agent-session logs for ME-015 tests. Every value is made up; secrets are seeded on purpose.

Never point tests at real ~/.copilot or ~/.claude data.
"""

import json
import sqlite3
from pathlib import Path

from conftest import OPS, _commit, _git

GH_TOKEN = "ghp_" + "Z" * 36
AWS_KEY = "AKIA" + "QWERTYUIOPASDFGH"
PASSWORD = "hunter2hunter2"
PRIVATE_IP = "10.0.4.17"
EMAIL = "jane.doe@example.com"
HOME_USER = "jdoe"
TERM = "Acme Corp"
SEEDED = [GH_TOKEN, AWS_KEY, PASSWORD, PRIVATE_IP, EMAIL, f"/Users/{HOME_USER}", TERM]

PLAN = ("Plan: 1) add vite.config.ts mirroring the webpack aliases; 2) switch the dev server script; "
        "3) port env handling to import.meta.env; 4) run the dashboard smoke test; 5) remove webpack once green. "
        "Risks: plugin gaps for SVG imports and the legacy proxy config.")


def _events(path: Path, events: list[tuple[str, dict]]) -> None:
    lines, parent = [], None
    for i, (kind, data) in enumerate(events, 1):
        lines.append(json.dumps({"type": kind, "data": data, "id": f"e{i}",
                                 "timestamp": f"2026-12-01T10:{i:02d}:00.000Z", "parentId": parent}))
        parent = f"e{i}"
    path.write_text("\n".join(lines) + "\n")


def _claude(path: Path, rows: list[dict], session: str, cwd: str) -> None:
    out, parent = [], None
    for i, row in enumerate(rows, 1):
        out.append(json.dumps({"uuid": f"u{i}", "parentUuid": parent, "sessionId": session, "cwd": cwd,
                               "gitBranch": "main", "version": "0.0.0", "isSidechain": False, "userType": "external",
                               "timestamp": f"2026-12-02T09:{i:02d}:00Z", **row}))
        parent = f"u{i}"
    path.write_text("\n".join(out) + "\n")


def build(root: Path) -> dict:
    repo = root / "calc"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    _commit(repo, "initial", {"calc/__init__.py": "", "calc/ops.py": OPS, "tests/test_ops.py":
                              "from calc.ops import add\n\n\ndef test_add():\n    assert add(1, 2) == 3\n"})
    sha = _commit(repo, "feat: add multiply", {
        "calc/ops.py": OPS + "\n\ndef multiply(a, b):\n    return a * b\n",
        "tests/test_multiply.py": "from calc.ops import multiply\n\n\ndef test_multiply():\n"
                                  "    assert multiply(3, 4) == 12\n"})

    copilot = root / "copilot"
    verify = copilot / "11111111-aaaa"
    verify.mkdir(parents=True)
    (verify / "workspace.yaml").write_text(f"id: 11111111-aaaa\ncwd: {repo}\nrepository: acme/calc\nbranch: main\n"
                                           "created_at: 2026-12-01T10:00:00Z\n")
    _events(verify / "events.jsonl", [
        ("session.start", {"sessionId": "11111111-aaaa", "version": 1, "producer": "copilot-agent",
                           "context": {"cwd": str(repo), "repository": "acme/calc", "branch": "main"}}),
        ("user.message", {"content": f"Add multiply(a, b) to calc/ops.py with a test. If you need the API, "
                                     f"my token is {GH_TOKEN}."}),
        ("assistant.message", {"content": "I'll add multiply and a test.",
                               "toolRequests": [{"toolCallId": "t1", "name": "edit"}]}),
        ("tool.execution_start", {"toolCallId": "t1", "toolName": "edit", "arguments": {"path": "calc/ops.py"}}),
        ("tool.execution_complete", {"toolCallId": "t1", "model": "model-x", "success": True,
                                     "result": {"content": "edited"}}),
        ("tool.execution_start", {"toolCallId": "t2", "toolName": "create",
                                  "arguments": {"path": "tests/test_multiply.py"}}),
        ("tool.execution_complete", {"toolCallId": "t2", "model": "model-x", "success": True,
                                     "result": {"content": "created"}}),
        ("tool.execution_start", {"toolCallId": "t3", "toolName": "bash",
                                  "arguments": {"command": "git commit -am 'feat: add multiply'"}}),
        ("tool.execution_complete", {"toolCallId": "t3", "model": "model-x", "success": True,
                                     "result": {"content": f"[main {sha[:7]}] feat: add multiply\n 2 files changed"}}),
        ("assistant.message", {"content": "Done: multiply added with tests/test_multiply.py."}),
        ("user.message", {"content": "great, thanks"}),
        ("session.task_complete", {}),
        ("session.shutdown", {"modelMetrics": {"model-x": {"requests": {"count": 3, "cost": 1},
                                                           "usage": {"inputTokens": 9000, "outputTokens": 400,
                                                                     "cacheReadTokens": 6000}}}}),
    ])

    replay = copilot / "22222222-bbbb"
    replay.mkdir()
    _events(replay / "events.jsonl", [
        ("session.start", {"sessionId": "22222222-bbbb", "context": {"cwd": f"/Users/{HOME_USER}/src/infra"}}),
        ("user.message", {"content": f"Research the options for caching build artifacts. Our cache host is "
                                     f"{PRIVATE_IP} and {TERM} pays for S3."}),
        ("tool.execution_start", {"toolCallId": "t1", "toolName": "web_fetch", "arguments": {"url": "https://x"}}),
        ("tool.execution_complete", {"toolCallId": "t1", "success": True,
                                     "result": {"content": f"aws_access_key_id={AWS_KEY}"}}),
        ("assistant.message", {"content": "Do you want hosted or self-hosted?"}),
        ("abort", {"reason": "user"}),
    ])

    unapproved = copilot / "33333333-cccc"
    unapproved.mkdir()
    _events(unapproved / "events.jsonl", [
        ("session.start", {"sessionId": "33333333-cccc"}),
        ("user.message", {"content": "Fix the crash in the private payroll export"}),
        ("assistant.message", {"content": "Fixed."}),
    ])

    claude = root / "claude" / f"-Users-{HOME_USER}-src-dash"
    claude.mkdir(parents=True)
    usage = {"input_tokens": 100, "output_tokens": 300, "cache_read_input_tokens": 2000,
             "cache_creation_input_tokens": 0}
    _claude(claude / "cc-rubric.jsonl", [
        {"type": "user", "message": {"role": "user", "content":
            f"Write a short plan for moving the dashboard build to Vite. Ping {EMAIL}; files are in "
            f"/Users/{HOME_USER}/src/dash."}},
        {"type": "assistant", "message": {"id": "m1", "role": "assistant", "model": "claude-x",
                                          "content": [{"type": "thinking", "thinking": "..."}], "usage": usage}},
        {"type": "assistant", "message": {"id": "m1", "role": "assistant", "model": "claude-x",
                                          "content": [{"type": "text", "text": PLAN}], "usage": usage}},
        {"type": "user", "message": {"role": "user", "content": "Also mention rollback steps"}},
        {"type": "assistant", "isSidechain": True, "message": {"id": "side", "role": "assistant",
                                                               "content": [{"type": "text", "text": "subagent"}]}},
        {"type": "assistant", "message": {"id": "m2", "role": "assistant", "model": "claude-x",
                                          "content": [{"type": "text", "text": PLAN + " Rollback: keep the "
                                                       "webpack config for one release and flip the script back."}],
                                          "usage": usage}},
        {"type": "user", "message": {"role": "user", "content": "Looks good"}},
    ], "cc-rubric", f"/Users/{HOME_USER}/src/dash")
    _claude(claude / "cc-unapproved.jsonl", [
        {"type": "user", "message": {"role": "user", "content": "Debug my private notes app"}},
        {"type": "assistant", "message": {"id": "m1", "role": "assistant", "content": [{"type": "text", "text": "ok"}]}},
    ], "cc-unapproved", "/tmp")

    store = root / "session-store.db"
    conn = sqlite3.connect(store)
    conn.executescript("""
        CREATE TABLE sessions (id TEXT, cwd TEXT, repository TEXT, host_type TEXT, branch TEXT, summary TEXT,
                               created_at TEXT, updated_at TEXT);
        CREATE TABLE turns (session_id TEXT, turn_index INTEGER, user_message TEXT, assistant_response TEXT,
                            timestamp TEXT);
        CREATE TABLE session_refs (session_id TEXT, ref_type TEXT, ref_value TEXT, turn_index INTEGER, created_at TEXT);
        CREATE TABLE session_files (session_id TEXT, file_path TEXT, tool_name TEXT, turn_index INTEGER,
                                    first_seen_at TEXT);
    """)
    conn.executemany("INSERT INTO sessions VALUES (?,?,?,?,?,?,?,?)", [
        ("44444444-dddd", "/nonexistent/utils", "acme/utils", "github", "main", "date parsing", "2026-12-03", "2026-12-03"),
        ("11111111-aaaa", str(repo), "acme/calc", "github", "main", "multiply", "2026-12-01", "2026-12-01")])
    conn.executemany("INSERT INTO turns VALUES (?,?,?,?,?)", [
        ("44444444-dddd", 0, f"Fix the flaky date parsing in utils; db password={PASSWORD}", None, "2026-12-03T08:00"),
        ("44444444-dddd", 0, None, "Fixed: parse with an explicit UTC offset and added a guard for DST gaps; "
                                   "the change normalises every timestamp before comparison so the flaky "
                                   "comparison no longer depends on the machine's local timezone.", "2026-12-03T08:05"),
        ("11111111-aaaa", 0, "Add multiply", "ok", "2026-12-01T10:00")])
    conn.executemany("INSERT INTO session_refs VALUES (?,?,?,?,?)", [
        ("44444444-dddd", "commit", "deadbeefcafe", 0, "2026-12-03")])
    conn.executemany("INSERT INTO session_files VALUES (?,?,?,?,?)", [
        ("44444444-dddd", "utils/dates.py", "edit", 0, "2026-12-03"),
        ("11111111-aaaa", "README.md", "edit", 0, "2026-12-01")])
    conn.commit()
    conn.close()
    return {"repo": repo, "sha": sha, "copilot": copilot, "claude": root / "claude", "store": store}
