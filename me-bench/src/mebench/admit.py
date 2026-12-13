"""Admission review: mechanical gate, deterministic checks, Harbor's checks, multi-model audit, successors.

Evidence order: the mechanical gate and deterministic checks decide first and cannot be overruled by
models; ``harbor check`` and the model auditors then flag contradictions, leakage, overspecified tests
and untested requirements. Every decision is written as a hashed receipt next to the task, cached
by content hash, and a successor version retires its predecessor with evidence.
"""

from __future__ import annotations

import hashlib
import re
import tarfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from mebench import audit, executors, harbor_checks, harbor_task, receipts
from mebench.models import ModelClient

MAX_FILE_CHARS = 20_000
MAX_PAYLOAD_CHARS = 80_000


@dataclass
class Auditor:
    id: str
    family: str
    client: ModelClient


@dataclass
class AdmitConfig:
    executor: executors.Executor
    auditors: list[Auditor] = field(default_factory=list)
    min_families: int = 2
    flake_repeats: int = 2
    check: Callable[[Path], dict] | None = None  # returns a harbor check_report.json
    check_family: str = "anthropic"
    check_model: str | None = None
    lint: Callable[[Path], list | dict] | None = None
    require_blind: bool = False
    force: bool = False
    config_sha256: str | None = None


def _tar_members(task_dir: Path) -> dict[str, bytes]:
    path = task_dir / "environment" / "repo.tar.gz"
    if not path.exists():
        return {}
    with tarfile.open(path) as tar:
        return {m.name.lstrip("./"): tar.extractfile(m).read() for m in tar.getmembers() if m.isfile()}


def deterministic_findings(task_dir: Path) -> list[dict]:
    """Model-free leakage checks; these override any model verdict."""
    findings = []
    hidden = {p.relative_to(task_dir / "tests" / "files").as_posix(): p.read_bytes()
              for p in (task_dir / "tests" / "files").rglob("*") if p.is_file()} \
        if (task_dir / "tests" / "files").is_dir() else {}
    visible = _tar_members(task_dir)
    for path, data in sorted(hidden.items()):
        if visible.get(path) == data:
            findings.append({"kind": "leakage", "citation": f"tests/files/{path}",
                             "detail": "hidden test file is already visible, unchanged, in the environment"})
    dockerfile = task_dir / "environment" / "Dockerfile"
    if dockerfile.exists():
        for line in dockerfile.read_text().splitlines():
            if re.match(r"\s*(COPY|ADD)\b.*\b(tests|solution)\b", line, re.I):
                findings.append({"kind": "leakage", "citation": f"environment/Dockerfile: {line.strip()}",
                                 "detail": "tests or solution copied into the agent's image"})
    instruction = (task_dir / "instruction.md").read_text() if (task_dir / "instruction.md").exists() else ""
    patch = task_dir / "solution" / "solution.patch"
    if patch.exists():
        squashed = re.sub(r"\s+", " ", instruction)
        for line in patch.read_text(errors="replace").splitlines():
            if line.startswith("+") and not line.startswith("+++"):
                code = re.sub(r"\s+", " ", line[1:]).strip()
                if len(code) >= 30 and code in squashed:
                    findings.append({"kind": "leakage", "citation": f"instruction.md contains: {code[:80]}",
                                     "detail": "the instruction reveals a line of the oracle solution"})
                    break
    return findings


def audit_payload(task_dir: Path) -> dict:
    budget = MAX_PAYLOAD_CHARS

    def take(text: str) -> str:
        nonlocal budget
        text = text[:min(MAX_FILE_CHARS, max(0, budget))]
        budget -= len(text)
        return text

    payload = {"instruction": take((task_dir / "instruction.md").read_text()),
               "task_toml": take((task_dir / "task.toml").read_text()), "tests": {}, "solution": {}}
    for kind in ("tests", "solution"):
        root = task_dir / kind
        for path in sorted(p for p in root.rglob("*") if p.is_file()) if root.is_dir() else []:
            if path.name == "instance.json":
                continue
            payload[kind][path.relative_to(task_dir).as_posix()] = take(path.read_text(errors="replace"))
    return payload


def run_auditor(auditor: Auditor, payload: dict) -> dict:
    req = audit.request("audit", model=auditor.client.model, family=auditor.family, payload=payload)
    entry = {"source": f"auditor:{auditor.id}", "family": auditor.family, "request_sha256": req["request_sha256"]}
    try:
        text = auditor.client.complete(audit.messages(req, payload))
        entry["response_sha256"] = hashlib.sha256(text.encode()).hexdigest()
        verdict = audit.validate_verdict("audit", audit.parse_json(text))
    except Exception as exc:  # a broken auditor is missing evidence, never a pass
        return {**entry, "error": f"{type(exc).__name__}: {exc}"[:600]}
    return {**entry, "findings": verdict["findings"], "admit": verdict["admit"]}


def find_task(store: Path, name: str) -> Path | None:
    for candidate in sorted(p for p in store.iterdir() if (p / "task.toml").is_file()):
        if candidate.name == name or harbor_task.read_toml(candidate).get("task", {}).get("name") == name:
            return candidate
    return None


def retire(predecessor: Path, successor: dict) -> dict:
    prior = receipts.read(predecessor)
    if prior is None:
        prior = receipts.build(predecessor, mechanical={"skipped": "retired without a prior receipt"},
                               executor="none")
    evidence = {"successor": successor["task"], "successor_version": successor.get("version"),
                "successor_receipt_sha256": successor["receipt_sha256"],
                "successor_state": successor["decision"]["state"],
                "predecessor_state": prior["decision"]["state"],
                "predecessor_reasons": prior["decision"].get("reasons", [])}
    retired = {**prior, "task_sha256": harbor_task.content_hash(predecessor), "created_at": receipts.now(),
               "decision": {"state": "retired", "reasons": [f"superseded by {successor['task']}"],
                            "evidence": evidence}}
    retired = receipts.seal(retired)
    receipts.write(predecessor, retired)
    return retired


def admit_task(task_dir: Path, cfg: AdmitConfig, blind_results: list[dict] | None = None) -> dict:
    task_dir = Path(task_dir)
    prior = receipts.current(task_dir)
    if prior and prior["decision"]["state"] == "retired" and not cfg.force:
        return prior
    if (prior and not cfg.force and prior.get("config_sha256") == cfg.config_sha256
            and prior["decision"]["state"] not in ("provisional", "error") and blind_results is None):
        return prior

    if prior and not prior["mechanical"].get("environment_error") and "passed" in prior["mechanical"]:
        mechanical = prior["mechanical"]
    else:
        mechanical = executors.mechanical(cfg.executor, task_dir, cfg.flake_repeats).to_dict()

    deterministic = deterministic_findings(task_dir)
    lint_record = None
    if cfg.lint:
        lint = cfg.lint(task_dir)
        if isinstance(lint, dict):
            lint_record = lint
        else:
            found, hygiene = harbor_checks.findings_from_lint(lint)
            deterministic += found
            lint_record = {"findings": found, "hygiene": hygiene}

    audits: list[dict] = []
    check_record = None
    gated = mechanical.get("passed") and not any(f["kind"] in audit.BLOCKING for f in deterministic)
    if gated:
        if cfg.check:
            check_record = harbor_checks.audit_from_check(cfg.check(task_dir), family=cfg.check_family,
                                                          model=cfg.check_model)
            audits.append(check_record)
        payload = audit_payload(task_dir)
        audits += [run_auditor(a, payload) for a in cfg.auditors]

    blind = ({"results": blind_results} if blind_results is not None else
             {"status": "required" if cfg.require_blind else "not_configured"})
    decision = audit.decide(mechanical=mechanical, deterministic=deterministic, audits=audits,
                            min_families=cfg.min_families, blind=blind)
    deferred = [a for a in audits if str(a.get("error", "")).startswith("Deferred")]
    if deferred and decision["state"] not in ("rejected", "error"):
        decision = {"state": "provisional", "reasons": ["deferred: judge rate limit; rerun `me-bench admit` later"]}
    receipt = receipts.build(task_dir, mechanical=mechanical, executor=cfg.executor.name,
                             deterministic=deterministic, harbor_check=check_record, harbor_lint=lint_record,
                             audits=[a for a in audits if a is not check_record], blind=blind, decision=decision,
                             config_sha256=cfg.config_sha256)
    meta = harbor_task.read_toml(task_dir).get("metadata", {}).get("mebench", {})
    predecessor = meta.get("predecessor")
    if predecessor and decision["state"] in receipts.ADMITTED:
        found = find_task(task_dir.parent, predecessor)
        if found is None:
            receipt = receipts.seal({**receipt, "predecessor": {"name": predecessor, "status": "not_found"}})
        else:
            receipt = receipts.seal({**receipt, "predecessor": {"name": predecessor, "status": "retired"}})
            retire(found, receipt)
    receipts.write(task_dir, receipt)
    return receipt


def task_dirs(paths: list[Path]) -> list[Path]:
    """Expand task dirs and task stores (directories of task dirs)."""
    found = []
    for path in map(Path, paths):
        if (path / "task.toml").is_file():
            found.append(path)
        elif path.is_dir():
            found += sorted(p for p in path.iterdir() if (p / "task.toml").is_file())
    return found
