"""Failure attribution: every non-pass is labelled model, task or harness, with a hashed receipt.

Deterministic evidence decides first (infrastructure errors, a dead endpoint, budget exhaustion).
Otherwise a cross-family judge panel reads the trial evidence; prompt, verdict schema and the
agreement rule (two families, confidence >= 0.7, else unresolved) are adapted from Michael Bench
``benchmarks/michael/curriculum/automation.py`` (Kerrigan, MIT).

Actions: model -> counts as a failure; harness -> rerun once (``me-bench run`` with the same run id);
task -> the task is excluded from the scorecard for every setup; unresolved -> counted, flagged.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from mebench import audit, harbor_task
from mebench.receipts import canonical_sha, now

PROMPT_VERSION = "mebench-attribution-v1 (from mb008-v1)"
ATTRIBUTION_PROMPT = """Read the agent trajectory, final patch and verifier log for a
failed benchmark attempt. Label the failure cause as exactly one of
model (the agent did not meet the instruction), task (instruction/checks are
wrong, ambiguous or leak), or harness (tooling, limits, transport, environment).
Cite concrete evidence lines. Output only JSON:
{"cause": "model"|"task"|"harness", "confidence": 0..1, "evidence": ["..."]}"""
CAUSES = ("model", "task", "harness")
ACTIONS = {"model": "record_model_result", "task": "exclude_task", "harness": "rerun_once",
           "unresolved": "rerun_once_then_reattribute"}

INFRA = re.compile(r"docker|environment|build|network|connection|refused|harbor not found|no trial result|"
                   r"oci|container|daemon|disk|permission denied|inspect eval error|ssl", re.I)
BUDGET = re.compile(r"AgentTimeout|agent exceeded|budget", re.I)
FILE = "attributions.jsonl"
MAX_EVIDENCE = 12_000


def deterministic(trial: dict) -> dict | None:
    """Rule-based cause, or None when judges are needed."""
    error = trial.get("error") or ""
    meter = trial.get("meter") or {}
    if trial["outcome"] == "error" and BUDGET.search(error):
        return {"cause": "model", "rule": "budget-noncompletion", "evidence": [error[:300]]}
    if trial["outcome"] == "error" and INFRA.search(error):
        return {"cause": "harness", "rule": "infrastructure-error", "evidence": [error[:300]]}
    if meter.get("requests") and meter.get("errors") == meter["requests"]:
        return {"cause": "harness", "rule": "endpoint-failed",
                "evidence": [f"all {meter['requests']} model requests failed"]}
    if trial["outcome"] == "error":
        return {"cause": "harness", "rule": "unclassified-error", "evidence": [error[:300] or "no error text"]}
    return None


def validate(body) -> dict:
    if not isinstance(body, dict) or set(body) != {"cause", "confidence", "evidence"}:
        raise audit.VerdictError("attribution fields must be exactly cause, confidence, evidence")
    if body["cause"] not in CAUSES:
        raise audit.VerdictError(f"attribution.cause: expected one of {CAUSES}")
    if type(body["confidence"]) not in (int, float) or not 0 <= body["confidence"] <= 1:
        raise audit.VerdictError("attribution.confidence: expected probability")
    if not isinstance(body["evidence"], list) or not body["evidence"]:
        raise audit.VerdictError("attribution.evidence: cite at least one line")
    return body


def route(verdicts: list[dict], *, threshold: float = 0.7, min_families: int = 2) -> dict:
    """Michael Bench rule: enough families agree with confidence, else unresolved."""
    valid = [v for v in verdicts if "error" not in v]
    causes = {v["cause"] for v in valid}
    families = {v["family"] for v in valid}
    if len(families) >= min_families and len(causes) == 1 and all(v["confidence"] >= threshold for v in valid):
        return {"cause": causes.pop()}
    return {"cause": "unresolved"}


def _tail(path: Path, limit: int) -> str | None:
    if not path.is_file():
        return None
    text = path.read_text(errors="replace")
    return text[-limit:]


def evidence(trial: dict, task_dir: Path | None, peers: list[dict]) -> dict:
    payload = {"task": trial["task"], "outcome": trial["outcome"], "error": trial.get("error"),
               "timings": trial.get("timings"), "meter": trial.get("meter"),
               "other_setups_on_this_task": [{"setup": p["setup"], "outcome": p["outcome"]} for p in peers]}
    if task_dir and (task_dir / "instruction.md").exists():
        payload["instruction"] = (task_dir / "instruction.md").read_text()[:MAX_EVIDENCE]
        receipt = task_dir / "mebench-admission.json"
        if receipt.exists():
            payload["admission"] = json.loads(receipt.read_text()).get("decision")
    trial_dir = Path((trial.get("artifacts") or {}).get("harbor_trial") or "/nonexistent")
    payload["verifier_output"] = _tail(trial_dir / "verifier" / "test-output.txt", MAX_EVIDENCE // 2)
    payload["trajectory_tail"] = _tail(trial_dir / "agent" / "trajectory.json", MAX_EVIDENCE)
    return payload


@dataclass
class Attributor:
    id: str
    family: str
    client: object  # models.ModelClient


@dataclass
class AttributionConfig:
    attributors: list[Attributor] = field(default_factory=list)
    min_families: int = 2
    threshold: float = 0.7
    deferred: int = 0  # trials left unattributed because the judges were rate limited


def request(model: str, family: str, payload: dict) -> dict:
    body = {"kind": "attribution", "prompt_version": PROMPT_VERSION, "prompt": ATTRIBUTION_PROMPT, "model": model,
            "family": family, "payload_sha256": canonical_sha(payload)}
    return {**body, "request_sha256": canonical_sha(body)}


def judge(attributor: Attributor, payload: dict) -> dict:
    req = request(attributor.client.model, attributor.family, payload)
    entry = {"attributor": attributor.id, "family": attributor.family, "request_sha256": req["request_sha256"]}
    try:
        text = attributor.client.complete([{"role": "system", "content": ATTRIBUTION_PROMPT},
                                           {"role": "user", "content": json.dumps(payload, indent=1)}])
        entry["response_sha256"] = hashlib.sha256(text.encode()).hexdigest()
        return {**entry, **validate(audit.parse_json(text))}
    except Exception as exc:
        return {**entry, "error": f"{type(exc).__name__}: {exc}"[:600]}


def trial_key(t: dict) -> str:
    return f"{t['run_id']}|{t['condition_sha256']}|{t['task']}|{t['repeat']}|{t['attempt']}"


def load(run_dir: Path) -> dict[str, dict]:
    path = Path(run_dir) / FILE
    found: dict[str, dict] = {}
    if path.exists():
        for line in path.read_text().splitlines():
            if line.strip():
                rec = json.loads(line)
                found[rec["trial_key"]] = rec
    return found


def final_attempts(trials: list[dict]) -> list[dict]:
    last: dict[tuple, dict] = {}
    for t in trials:
        key = (t["run_id"], t["condition_sha256"], t["task"], t["repeat"])
        if key not in last or t["attempt"] >= last[key]["attempt"]:
            last[key] = t
    return list(last.values())


def attribute_run(run_dir: Path, task_dirs: dict[str, Path], cfg: AttributionConfig, *, force: bool = False) -> list[dict]:
    """Attribute every final non-pass in a run; returns the new receipts (existing ones are kept)."""
    run_dir = Path(run_dir)
    trials = [json.loads(line) for line in (run_dir / "trials.jsonl").read_text().splitlines() if line.strip()]
    finals = final_attempts(trials)
    existing = {} if force else load(run_dir)
    new = []
    with (run_dir / FILE).open("a") as out:
        for t in finals:
            if t["outcome"] == "pass":
                continue
            key = trial_key(t)
            if key in existing:
                continue
            peers = [p for p in finals if p["task"] == t["task"] and p is not t]
            rule = deterministic(t)
            receipt = {"schema": "mebench.attribution/v1", "trial_key": key, "setup": t["setup"], "task": t["task"],
                       "repeat": t["repeat"], "attempt": t["attempt"], "outcome": t["outcome"], "created_at": now()}
            if rule:
                receipt.update(method="deterministic", **rule)
            elif cfg.deferred:
                cfg.deferred += 1
                continue
            else:
                base = t["task"].split("#", 1)[0]
                payload = evidence(t, task_dirs.get(base), peers)
                verdicts = [judge(a, payload) for a in cfg.attributors]
                if any(str(v.get("error", "")).startswith("Deferred") for v in verdicts):
                    cfg.deferred += 1  # no receipt: the next `me-bench attribute` retries this trial
                    continue
                decided = route(verdicts, threshold=cfg.threshold, min_families=cfg.min_families)
                receipt.update(method="panel", cause=decided["cause"], verdicts=verdicts,
                               payload_sha256=canonical_sha(payload))
            receipt["action"] = ACTIONS[receipt["cause"]]
            receipt["counts_as_model_failure"] = receipt["cause"] in ("model", "unresolved")
            receipt["receipt_sha256"] = canonical_sha({k: v for k, v in receipt.items() if k != "created_at"})
            out.write(json.dumps(receipt, sort_keys=True) + "\n")
            new.append(receipt)
    return new


def task_index(task_dirs: list[Path]) -> dict[str, Path]:
    return {harbor_task.read_toml(d).get("task", {}).get("name", d.name): d for d in task_dirs}
