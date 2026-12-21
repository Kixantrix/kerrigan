"""Turn approved, redacted agent sessions into tasks, rubric tasks and replay traces, plus a work-type mix.

Flow: discover (explicit source paths only) -> list (dry run: redacted previews, nothing written) ->
the user approves sessions or whole sources in an approvals file -> mine (approved sessions only):

- verifiable: the session ended in an accepted commit that changed tests and source; the commit becomes a
  Harbor task through the PR miner and must pass the same mechanical gate. The instruction is the
  session's own first request; follow-ups drive the simulated user.
- rubric: an accepted outcome without tests (an answer, plan or untested change); criteria come from the
  request, the user's corrections and the accepted outcome. Graded by a judge panel and disclosed as such.
- replay: anything else (aborted, rejected or unclear outcome): a trace for speed, cost and context
  profiling, never graded.

Everything written is produced from the redacted session; repository changes that contain secrets are
rejected rather than altered.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from mebench import envbuild, executors, harbor_task, mine, receipts
from mebench.redact import Redactor
from mebench.sessions import Session, Turn

NEGATIVE = re.compile(r"^\s*(no\b|nope|wrong|that'?s not|this is not|doesn'?t work|didn'?t work|still (fails|broken)|"
                      r"revert|undo|stop\b|never ?mind|forget it|cancel)", re.I)
CORRECTION = re.compile(r"^\s*(no\b|actually|instead|also\b|but\b|wrong|that'?s not|please (also|change|fix)|"
                        r"you (missed|forgot)|don'?t|make sure|can you also)", re.I)
WORK_TYPES = [
    ("review", r"\breview\b|feedback on (the|my) (pr|pull request|change)"),
    ("fix", r"\b(fix|bug|error|failing|fails|broken|crash|exception|debug)\b"),
    ("refactor", r"\b(refactor|rename|clean ?up|restructure)\b"),
    ("test", r"\b(add|write) (unit |integration )?tests\b|\btest coverage\b"),
    ("docs", r"\b(docs?|readme|document(ation)?|changelog)\b"),
    ("ops", r"\b(deploy|server|docker|ssh|restart|install|configure|infra|pipeline|ci)\b"),
    ("plan", r"\b(plan|design|architecture|roadmap|spec|break (it|this) down)\b"),
    ("research", r"\b(research|compare|investigate|what is|how does|find out|options for|which .* should)\b"),
    ("implement", r"\b(add|implement|build|create|support|feature)\b"),
]
APPROVALS_SCHEMA = "mebench.session-approvals/v1"


def key(session: Session) -> str:
    return f"{session.source}:{session.id}"


ACK = re.compile(r"^\s*(ok(ay)?|thanks?|thank you|great|good|looks good|lgtm|yes|yep|sure|go( ahead)?|continue|done)"
                 r"[\s.!,]*$", re.I)


def new_request(turn: Turn, previous_assistant: str) -> bool:
    """A user message that starts new work rather than steering the current request."""
    text = turn.text.strip()
    if turn.origin == "autopilot" or turn.delivery == "steering":
        return False
    if "<cross_session_message>" in text or turn.origin == "agent":
        return True
    if len(text) < 40 or ACK.search(text) or CORRECTION.search(text):
        return False
    return not previous_assistant.rstrip().endswith("?")


def split_episodes(session: Session) -> list[Session]:
    """One episode per new user request; a commit closes the episode it was made in.

    Episodes get ids ``<session>#e<n>``. Commits and edited files are re-derived from each episode's own tool
    calls; session-level outcomes (task completion, abort, usage) stay with the last episode only.
    """
    from mebench.sessions import _finish_tools
    groups: list[list[Turn]] = []
    last_assistant, committed = "", False
    for turn in session.turns:
        if turn.role == "user" and (not groups or committed or new_request(turn, last_assistant)):
            groups.append([])
            committed = False
        if not groups:
            groups.append([])
        groups[-1].append(turn)
        if turn.role == "assistant":
            last_assistant = turn.text
        elif turn.role == "tool" and "git commit" in str((turn.args or {}).get("command", "") if isinstance(turn.args, dict)
                                                         else turn.args) and turn.success is not False:
            committed = True
    if len(groups) <= 1:
        return [session]
    episodes = []
    for index, turns in enumerate(groups, 1):
        last = index == len(groups)
        episode = Session(source=session.source, id=f"{session.id}#e{index}", path=session.path, cwd=session.cwd,
                          repo=session.repo, branch=session.branch, started=turns[0].timestamp or session.started,
                          ended=turns[-1].timestamp, models=list(session.models), turns=list(turns),
                          usage=session.usage if last else {}, completed=session.completed if last else None,
                          aborted=session.aborted if last else False)
        _finish_tools(episode)
        episodes.append(episode)
    return episodes


# --- approvals -------------------------------------------------------------------------------------

def load_approvals(path: Path | None) -> dict:
    if path and Path(path).exists():
        data = json.loads(Path(path).read_text())
        if data.get("schema") != APPROVALS_SCHEMA:
            raise ValueError(f"{path}: not a me-bench approvals file")
        return data
    return {"schema": APPROVALS_SCHEMA, "sources": {}, "sessions": {}, "extra_terms": []}


def save_approvals(path: Path, data: dict) -> None:
    Path(path).write_text(json.dumps(data, indent=1, sort_keys=True) + "\n")


def approved(session: Session, approvals: dict) -> bool:
    decision = approvals["sessions"].get(key(session))
    if decision is None and "#" in session.id:
        decision = approvals["sessions"].get(key(session).split("#", 1)[0])
    if decision is not None:
        return decision == "approved"
    return approvals["sources"].get(session.source) is True


# --- classification ------------------------------------------------------------------------------

def origin(session: Session) -> str:
    """Who asked for this episode's work: the human, another agent session, or unknown."""
    first = session.user_messages[0] if session.user_messages else None
    return (first.origin or "human") if first else "unknown"


def work_type(session: Session) -> str:
    first = session.user_messages[0].text.lower() if session.user_messages else ""
    for kind, pattern in WORK_TYPES:
        if re.search(pattern, first):
            return kind
    if session.files:
        return "implement"
    if any(t.tool and re.search(r"fetch|search|web|view|read|grep", t.tool, re.I) for t in session.tool_calls):
        return "research"
    return "qa"


def accepted(session: Session) -> tuple[bool, str]:
    if session.aborted:
        return False, "session aborted"
    users = session.user_messages
    if not users:
        return False, "no user message"
    if len(users) > 1 and NEGATIVE.search(users[-1].text):
        return False, "last user message rejects the outcome"
    if not any(t.role == "assistant" for t in session.turns) and not session.files:
        return False, "no assistant outcome"
    return True, "completed" if session.completed else "not rejected"


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout


def resolve_commit(session: Session) -> tuple[Path, str] | None:
    """(repo root, full sha) for the session's last referenced commit, if the repo is on this machine."""
    if not session.commits or not session.cwd or not Path(session.cwd).is_dir():
        return None
    try:
        root = Path(_git(Path(session.cwd), "rev-parse", "--show-toplevel").strip())
        sha = _git(root, "rev-parse", "--verify", f"{session.commits[-1]}^{{commit}}").strip()
        return root, sha
    except subprocess.CalledProcessError:
        return None


def classify(session: Session) -> dict:
    ok, why = accepted(session)
    if not ok:
        return {"class": "replay", "reason": why}
    found = resolve_commit(session)
    if found:
        root, sha = found
        files = [f for f in _git(root, "diff-tree", "--no-commit-id", "--name-only", "-r", sha).splitlines() if f]
        tests = [f for f in files if mine.is_test(f, mine.TEST_PATTERNS)]
        if tests and len(tests) < len(files):
            return {"class": "verifiable", "reason": "accepted commit changes tests and source",
                    "repo": str(root), "commit": sha}
        return {"class": "rubric", "reason": "accepted commit without test changes", "repo": str(root), "commit": sha}
    if session.commits:
        return {"class": "rubric", "reason": "commit not available on this machine"}
    final = next((t.text for t in reversed(session.turns) if t.role == "assistant"), "")
    if len(final) >= 200 or session.files:
        return {"class": "rubric", "reason": "accepted answer or change without tests"}
    return {"class": "replay", "reason": "no substantial accepted outcome"}


# --- simulated user ----------------------------------------------------------------------------------

def user_script(session: Session) -> list[dict]:
    """Follow-ups after the first request, each tagged with what prompted it in the transcript."""
    script, last_assistant = [], ""
    users_seen = 0
    for turn in session.turns:
        if turn.role == "assistant":
            last_assistant = turn.text
        elif turn.role == "user":
            users_seen += 1
            if users_seen == 1:
                continue
            trigger = ("correction" if CORRECTION.search(turn.text) else
                       "answer" if last_assistant.rstrip().endswith("?") else "continuation")
            script.append({"index": users_seen - 1, "trigger": trigger, "message": turn.text})
    return script


class SimulatedUser:
    """Replays the transcript's own follow-ups: one per agent turn, then ends the conversation."""

    def __init__(self, script: list[dict]):
        self.script, self.position = list(script), 0

    def reply(self, agent_message: str) -> str | None:
        if self.position >= len(self.script):
            return None
        message = self.script[self.position]["message"]
        self.position += 1
        return message

    @property
    def done(self) -> bool:
        return self.position >= len(self.script)


def persona(session: Session, script: list[dict]) -> str:
    """Persona text for Harbor's simulated user (``harbor run --user-persona-path``)."""
    lines = ["You are the developer who asked for this work. Stay terse and in character.",
             "After each agent turn, send the next message below, in order, adapting only its wording to the",
             "agent's last reply. When the list is used up and the work looks done, reply exactly: done.", ""]
    lines += [f"{i}. ({s['trigger']}) {s['message']}" for i, s in enumerate(script, 1)]
    return "\n".join(lines) + "\n"


# --- outputs ---------------------------------------------------------------------------------------------

def redacted_copy(session: Session, redactor: Redactor) -> Session:
    data = redactor.any(asdict(session))
    data["turns"] = [Turn(**t) for t in data["turns"]]
    return Session(**data)


def instruction(session: Session) -> str:
    first = session.user_messages[0].text.strip() if session.user_messages else ""
    return first + "\n"


def profile(session: Session) -> dict:
    tools = Counter(t.tool for t in session.tool_calls if t.tool)
    return {"turns": len(session.turns), "user_messages": len(session.user_messages),
            "assistant_messages": sum(t.role == "assistant" for t in session.turns),
            "tool_calls": len(session.tool_calls), "tools": dict(tools.most_common()),
            "files_edited": len(session.files), "usage": session.usage or None, "models": session.models,
            "started": session.started, "ended": session.ended}


def rubric(session: Session, outcome: str | None) -> dict:
    request = session.user_messages[0].text.strip() if session.user_messages else ""
    criteria = [{"id": "c1", "source": "request", "text": f"Does what the request asks: {request[:400]}"}]
    for s in user_script(session):
        if s["trigger"] == "correction":
            criteria.append({"id": f"c{len(criteria) + 1}", "source": "correction", "text": s["message"][:400]})
    criteria.append({"id": f"c{len(criteria) + 1}", "source": "outcome",
                     "text": "Agrees in substance with the accepted outcome (reference below); wording may differ."})
    return {"grading": "judge-panel", "disclosure": "judge-graded (no executable tests)", "criteria": criteria,
            "reference": {"final_answer": outcome, "files_edited": session.files}}


@dataclass
class SessionMineConfig:
    out: Path
    approvals: dict
    held_out: float = 0.2
    flake_repeats: int = 2
    test_cmd: str | None = None
    builder: Any = field(default_factory=envbuild.PythonBuilder)


def _write_task_toml(task_dir: Path, name: str, meta: dict, extra: dict | None = None) -> None:
    toml = {"schema_version": harbor_task.SCHEMA_VERSION, "task": {"name": name, "keywords": ["me-bench", meta["work_type"]]},
            "metadata": {"mebench": meta}, **(extra or {})}
    (task_dir / "task.toml").write_text(harbor_task.dumps_toml(toml))


def mine_sessions(sessions: list[Session], cfg: SessionMineConfig, executor: executors.Executor) -> dict:
    out = Path(cfg.out)
    for sub in ("tasks", "rubric", "replays"):
        (out / sub).mkdir(parents=True, exist_ok=True)
    report: dict[str, Any] = {"sessions": [], "skipped_unapproved": 0}
    mix = Counter()
    by_class = Counter()
    tokens = Counter()
    for original in sessions:
        if not approved(original, cfg.approvals):
            report["skipped_unapproved"] += 1
            continue
        redactor = Redactor(extra_terms=cfg.approvals.get("extra_terms", []))
        session = redacted_copy(original, redactor)
        kind = work_type(session)
        decision = classify(original)
        slug = mine.slug(f"{original.source}-{original.id}")[:48]
        name = f"session/{slug}"
        split = mine.split_for(name, cfg.held_out)
        script = user_script(session)
        entry = {"key": key(session), "work_type": kind, "class": decision["class"], "reason": decision["reason"],
                 "redactions": dict(redactor.counts), "multi_turn": bool(script)}
        provenance = {"source_repo": session.repo or "local", "session": key(session)}

        if decision["class"] == "verifiable":
            entry.update(_verifiable(original, session, decision, cfg, executor, slug, name, kind, split,
                                     script, provenance))
        if entry["class"] == "rubric":
            task_dir = out / "rubric" / slug
            shutil.rmtree(task_dir, ignore_errors=True)
            task_dir.mkdir(parents=True)
            (task_dir / "instruction.md").write_text(instruction(session))
            final = next((t.text for t in reversed(session.turns) if t.role == "assistant"), None)
            (task_dir / "rubric.json").write_text(json.dumps(rubric(session, final), indent=1) + "\n")
            _write_user(task_dir, session, script)
            meta = {"work_type": kind, "split": split, "version": 1, "source": "session", "kind": "rubric",
                    "privacy": "private", "provenance": provenance}
            _write_task_toml(task_dir, name, meta)
            entry["output"] = str(task_dir.relative_to(out))
        if entry["class"] == "replay":
            path = out / "replays" / f"{slug}.json"
            path.write_text(json.dumps({"key": key(session), "source": session.source, "work_type": kind,
                                        "split": split, "graded": False, "reason": entry["reason"],
                                        "first_request": instruction(session), "user_script": script,
                                        "profile": profile(session)}, indent=1) + "\n")
            entry["output"] = str(path.relative_to(out))
        mix[kind] += 1
        by_class[entry["class"]] += 1
        if session.usage:
            tokens[kind] += session.usage.get("input_tokens", 0) + session.usage.get("output_tokens", 0)
        report["sessions"].append(entry)
    total = sum(mix.values())
    mix_doc = {"schema": "mebench.work-mix/v1", "basis": "approved sessions", "sessions": total,
               "counts": dict(sorted(mix.items())),
               "shares": {k: round(v / total, 4) for k, v in sorted(mix.items())} if total else {},
               "token_shares": ({k: round(v / sum(tokens.values()), 4) for k, v in sorted(tokens.items())}
                                if sum(tokens.values()) else None),
               "by_class": dict(sorted(by_class.items()))}
    (out / "mix.json").write_text(json.dumps(mix_doc, indent=1) + "\n")
    report["mix"] = mix_doc
    (out / "session-report.json").write_text(json.dumps(report, indent=1) + "\n")
    return report


def _write_user(task_dir: Path, session: Session, script: list[dict]) -> None:
    if not script:
        return
    (task_dir / "user").mkdir(exist_ok=True)
    (task_dir / "user" / "script.json").write_text(json.dumps(script, indent=1) + "\n")
    (task_dir / "user" / "persona.md").write_text(persona(session, script))


def _verifiable(original, session, decision, cfg, executor, slug, name, kind, split, script, provenance) -> dict:
    repo, sha = Path(decision["repo"]), decision["commit"]
    base = _git(repo, "rev-parse", f"{sha}^1").strip()
    subject = session.user_messages[0].text.splitlines()[0][:120] if session.user_messages else "session change"
    change = mine.Change(sha, base, subject, "", None)
    mcfg = mine.MineConfig(repo=repo, out=cfg.out / "tasks", repo_name=session.repo or f"local/{repo.name}",
                           builder=cfg.builder, test_cmd=cfg.test_cmd, held_out=cfg.held_out,
                           flake_repeats=cfg.flake_repeats)
    task_dir = cfg.out / "tasks" / slug
    try:
        info = mine.build_task(mcfg, change, task_dir)
    except mine.Rejected as exc:
        shutil.rmtree(task_dir, ignore_errors=True)
        return {"class": "rubric", "reason": f"commit not minable ({exc.reason}); kept as rubric"}
    leak = Redactor()
    for path in [task_dir / "solution" / "solution.patch", *sorted((task_dir / "tests" / "files").rglob("*"))]:
        if path.is_file():
            leak.text(path.read_text(errors="replace"))
    secrets = {k: v for k, v in leak.counts.items() if k not in ("email", "phone", "ip-address", "home-user",
                                                                 "windows-user", "term")}
    if secrets:
        shutil.rmtree(task_dir)
        return {"class": "replay", "reason": f"repository change contains secrets ({', '.join(sorted(secrets))}); "
                "not turned into a task"}
    (task_dir / "instruction.md").write_text(instruction(session))
    _write_user(task_dir, session, script)
    toml = harbor_task.read_toml(task_dir)
    meta = {**toml["metadata"]["mebench"], "work_type": kind, "split": split, "source": "session",
            "provenance": {**toml["metadata"]["mebench"]["provenance"], **provenance,
                           "source_repo": session.repo or toml["metadata"]["mebench"]["provenance"]["source_repo"]}}
    if script:
        meta["multi_turn"] = True
    _write_task_toml(task_dir, name, meta, {k: v for k, v in toml.items()
                                             if k in ("verifier", "agent", "environment")})
    gate = executors.mechanical(executor, task_dir, cfg.flake_repeats)
    result = gate.to_dict()
    if gate.environment_error or gate.reasons:
        shutil.rmtree(task_dir)
        why = gate.environment_error or ",".join(gate.reasons)
        return {"class": "rubric", "reason": f"mechanical gate failed ({why}); kept as rubric", "mechanical": result}
    receipts.write(task_dir, receipts.build(task_dir, mechanical=result, executor=executor.name))
    return {"output": str(task_dir.relative_to(cfg.out)), "mechanical": result, "task": info["task"]}
