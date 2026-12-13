"""Mine Harbor-format tasks from a repository's merged pull requests.

For each merged change ``reference`` with first parent ``base``:
- the non-test diff becomes the oracle (``solution/solution.patch``);
- the test diff's files become hidden tests (``tests/files/``), overlaid on the agent's tree by the verifier;
- the environment is the base tree, vendored, plus a Dockerfile from an environment builder;
- the mechanical gate runs Harbor's ``nop`` (base must fail) and ``oracle`` (must pass, repeated for flakes).

Changes without test changes, without source changes, too large, or failing the gate are rejected with a
reason. Git helpers adapted from Michael Bench ``benchmarks/michael/curriculum/mining/mine.py``
(Kerrigan, MIT), which used SWE-bench field names; ``instance.json`` keeps them.
"""

from __future__ import annotations

import gzip
import hashlib
import io
import json
import re
import shlex
import shutil
import subprocess
import tarfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from mebench import envbuild, executors, harbor_task, receipts

TEST_PATTERNS = [
    r"(^|/)(tests?|__tests__|spec)/",
    r"(^|/)test_[^/]*\.py$",
    r"(^|/)[^/]*_test\.(py|go)$",
    r"(^|/)[^/]*\.(test|spec)\.[cm]?[jt]sx?$",
    r"(^|/)[^/]*Tests?\.(java|kt|cs)$",
]
WORK_TYPES = [
    (r"^(fix|bug|hotfix)\b", "fix"),
    (r"^(feat|feature|add|implement)\b", "implement"),
    (r"^refactor\b", "refactor"),
    (r"^perf\b", "perf"),
    (r"^(docs?|chore|ci|build|test)\b", "maintenance"),
]
PR_SUBJECT = re.compile(r"\(#(\d+)\)\s*$|^Merge pull request #(\d+)")


def git(repo: Path, *args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True).stdout


def tree_tar_gz(repo: Path, commit: str) -> bytes:
    """Deterministic gzip of ``git archive`` (mtime 0) so task content hashes are stable."""
    raw = git(repo, "archive", "--format=tar", commit)
    out = io.BytesIO()
    with gzip.GzipFile(fileobj=out, mode="wb", mtime=0) as gz:
        gz.write(raw)
    return out.getvalue()


@dataclass
class Change:
    reference: str
    base: str
    subject: str
    body: str
    pr: int | None

    @property
    def title(self) -> str:
        if self.subject.startswith("Merge pull request") and self.body.strip():
            return self.body.strip().splitlines()[0]
        return re.sub(r"\s*\(#\d+\)\s*$", "", self.subject)

    @property
    def description(self) -> str:
        body = self.body.strip()
        if self.subject.startswith("Merge pull request"):
            body = "\n".join(body.splitlines()[1:]).strip()
        return re.sub(r"<!--.*?-->", "", body, flags=re.S).strip()


@dataclass
class MineConfig:
    repo: Path
    out: Path
    repo_name: str
    rev: str = "HEAD"
    since: str | None = None
    max_tasks: int = 20
    max_candidates: int = 200
    builder: Any = field(default_factory=envbuild.PythonBuilder)
    test_cmd: str | None = None
    test_patterns: list[str] = field(default_factory=lambda: list(TEST_PATTERNS))
    max_patch_lines: int = 1500
    held_out: float = 0.2
    flake_repeats: int = 2
    require_pr: bool = True
    prs: dict[int, dict] = field(default_factory=dict)
    agent_timeout_sec: float = 3600.0
    verifier_timeout_sec: float = 600.0


def changes(cfg: MineConfig) -> list[Change]:
    args = ["log", "--first-parent", "--format=%H%x00%P%x00%s%x00%b%x1e", cfg.rev]
    if cfg.since:
        args.insert(2, f"--since={cfg.since}")
    found = []
    for record in git(cfg.repo, *args).decode(errors="replace").split("\x1e"):
        record = record.strip("\n")
        if not record:
            continue
        sha, parents, subject, body = (record.split("\0") + [""] * 4)[:4]
        parents = parents.split()
        if not parents:
            continue
        match = PR_SUBJECT.search(subject)
        pr = int(match.group(1) or match.group(2)) if match else None
        if cfg.require_pr and pr is None:
            continue
        found.append(Change(sha, parents[0], subject, body, pr))
        if len(found) >= cfg.max_candidates:
            break
    return found


def is_test(path: str, patterns: list[str]) -> bool:
    return any(re.search(p, path) for p in patterns)


def work_type(title: str) -> str:
    lowered = title.lower()
    for pattern, kind in WORK_TYPES:
        if re.search(pattern, lowered):
            return kind
    return "implement"


def split_for(name: str, held_out: float) -> str:
    bucket = int(hashlib.sha256(name.encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
    return "held-out" if bucket < held_out else "dev"


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9._-]+", "-", text.lower()).strip("-")[:64] or "repo"


def instruction(change: Change, pr_info: dict | None) -> str:
    title = (pr_info or {}).get("title") or change.title
    body = (pr_info or {}).get("body") or change.description
    body = re.sub(r"<!--.*?-->", "", body or "", flags=re.S).strip()
    parts = [f"# {title}", ""]
    if body:
        parts += [body, ""]
    parts += ["---", "", "The repository is checked out at `/app`. Make the change described above. "
              "Hidden tests will check the behaviour; you may add or update tests too."]
    return "\n".join(parts) + "\n"


class Rejected(Exception):
    def __init__(self, reason: str, detail: str = ""):
        super().__init__(reason)
        self.reason, self.detail = reason, detail


def build_task(cfg: MineConfig, change: Change, task_dir: Path) -> dict:
    """Write a candidate Harbor task directory; raise Rejected for unusable changes."""
    repo = cfg.repo
    files = [p for p in git(repo, "diff", "--name-only", "--no-renames", change.base, change.reference)
             .decode().splitlines() if p]
    tests = [p for p in files if is_test(p, cfg.test_patterns)]
    sources = [p for p in files if p not in tests]
    if not tests:
        raise Rejected("no_test_change", "needs a generated verifier")
    if not sources:
        raise Rejected("no_source_change", "only tests changed")
    patch = git(repo, "diff", "--binary", "--no-renames", change.base, change.reference, "--", *sources)
    size = sum(1 for line in patch.splitlines() if line[:1] in (b"+", b"-") and line[:3] not in (b"+++", b"---"))
    if size > cfg.max_patch_lines:
        raise Rejected("too_large", f"{size} changed lines > {cfg.max_patch_lines}")
    present = set(git(repo, "ls-tree", "-r", "--name-only", change.reference).decode().splitlines())
    runnable = [t for t in tests if t in present]
    deleted = [t for t in tests if t not in present]
    if not runnable:
        raise Rejected("tests_deleted_only")
    base_files = set(git(repo, "ls-tree", "-r", "--name-only", change.base).decode().splitlines())
    try:
        dockerfile = cfg.builder.dockerfile(base_files, lambda p: git(repo, "show", f"{change.base}:{p}"))
    except envbuild.BuilderError as exc:
        raise Rejected("environment_unbuildable", str(exc)) from exc
    test_cmd = cfg.test_cmd or cfg.builder.default_test_cmd
    if not test_cmd:
        raise ValueError("no test command: pass --test-cmd (or use a builder with a default)")
    test_cmd = test_cmd.replace("{tests}", " ".join(shlex.quote(t) for t in runnable))

    owner = cfg.repo_name.split("/")[0]
    stem = slug(cfg.repo_name.split("/")[-1]) + (f"-pr{change.pr}" if change.pr else f"-{change.reference[:12]}")
    name = f"{slug(owner)}/{stem}"
    pr_info = cfg.prs.get(change.pr) if change.pr else None
    kind = work_type((pr_info or {}).get("title") or change.title)
    split = split_for(name, cfg.held_out)

    if task_dir.exists():
        shutil.rmtree(task_dir)
    (task_dir / "environment").mkdir(parents=True)
    (task_dir / "environment" / "Dockerfile").write_text(dockerfile)
    (task_dir / "environment" / "repo.tar.gz").write_bytes(tree_tar_gz(repo, change.base))
    (task_dir / "solution").mkdir()
    (task_dir / "solution" / "solution.patch").write_bytes(patch)
    harbor_task.write_executable(task_dir / "solution" / "solve.sh", harbor_task.SOLVE_SH)
    for path in runnable:
        target = task_dir / "tests" / "files" / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(git(repo, "show", f"{change.reference}:{path}"))
    harbor_task.write_executable(task_dir / "tests" / "test.sh", harbor_task.test_script(test_cmd, deleted))
    (task_dir / "instruction.md").write_text(instruction(change, pr_info))
    provenance = {"source_repo": cfg.repo_name, "base_ref": change.base, "reference_ref": change.reference}
    if change.pr:
        provenance["pull_request"] = f"{cfg.repo_name}#{change.pr}"
    toml = {
        "schema_version": harbor_task.SCHEMA_VERSION,
        "task": {"name": name, "description": (pr_info or {}).get("title") or change.title,
                 "keywords": ["me-bench", kind]},
        "metadata": {"mebench": {"work_type": kind, "split": split, "version": 1, "source": "mined",
                                 "privacy": "private", "provenance": provenance}},
        "verifier": {"timeout_sec": cfg.verifier_timeout_sec, "environment_mode": "shared",
                     "network_mode": "no-network"},
        "agent": {"timeout_sec": cfg.agent_timeout_sec},
        "environment": {"workdir": "/app"},
    }
    (task_dir / "task.toml").write_text(harbor_task.dumps_toml(toml))
    swe = {"instance_id": stem, "repo": cfg.repo_name, "pr": change.pr, "base_commit": change.base,
           "reference_commit": change.reference, "source_files": sources, "test_files": tests,
           "test_cmd": test_cmd}
    return {"task": name, "dir": task_dir.name, "pr": change.pr, "reference": change.reference,
            "work_type": kind, "split": split, "swe": swe}


def mine(cfg: MineConfig, executor: executors.Executor) -> dict:
    cfg.out.mkdir(parents=True, exist_ok=True)
    staging = cfg.out / ".staging"
    report: dict[str, Any] = {"repo": cfg.repo_name, "rev": cfg.rev, "builder": cfg.builder.name,
                              "executor": executor.name, "emitted": [], "rejected": [], "errors": []}
    for change in changes(cfg):
        if len(report["emitted"]) >= cfg.max_tasks:
            break
        ident = {"reference": change.reference, "pr": change.pr}
        candidate = staging / change.reference[:12]
        try:
            info = build_task(cfg, change, candidate)
        except Rejected as exc:
            report["rejected"].append({**ident, "reason": exc.reason, "detail": exc.detail})
            continue
        gate = executors.mechanical(executor, candidate, cfg.flake_repeats)
        result = gate.to_dict()
        if gate.environment_error:
            report["errors"].append({**ident, "error": gate.environment_error})
            shutil.rmtree(candidate)
            continue
        if gate.reasons:
            report["rejected"].append({**ident, "reason": ",".join(gate.reasons), "detail": "mechanical gate",
                                       "mechanical": result})
            shutil.rmtree(candidate)
            continue
        final = cfg.out / Path(info["task"]).name
        if final.exists():
            shutil.rmtree(final)
        candidate.rename(final)
        (final / "tests" / "instance.json").write_text(json.dumps(info.pop("swe"), indent=1) + "\n")
        receipts.write(final, receipts.build(final, mechanical=result, executor=executor.name))
        report["emitted"].append({**info, "dir": final.name, "mechanical": result})
    shutil.rmtree(staging, ignore_errors=True)
    (cfg.out / "mining-report.json").write_text(json.dumps(report, indent=1) + "\n")
    return report
