"""Rubric tasks: answered by the setup's model, graded by a cross-family judge panel (disclosed as judge-graded).

Answering is a plain model call to the setup's endpoint (through the metering proxy), replaying the
task's simulated user for multi-turn tasks; it does not go through the setup's agent harness.
Grading follows Michael Bench's quality-panel rules (``benchmarks/michael/curriculum/automation.py``,
Kerrigan, MIT): judges from at least ``min_families`` families, none from the family under test;
a criterion is met when a majority of judges say so; a trial passes when every criterion is met.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path

from mebench import audit, models
from mebench.receipts import canonical_sha
from mebench.session_mine import SimulatedUser

PROMPT_VERSION = "mebench-rubric-v1"
JUDGE_PROMPT = """You grade one answer against a rubric. You see the original request, the
conversation (including the user's follow-ups), the answer under review, the rubric criteria and a
reference outcome the user accepted. For each criterion decide whether the answer meets it; the
reference shows one acceptable outcome, not the only one. Judge substance, not wording or length.
Output only JSON: {"criteria": {"<criterion id>": {"met": true|false, "why": "..."}}}"""


@dataclass
class Judge:
    id: str
    family: str
    client: object


@dataclass
class RubricBackend:
    judges: list[Judge] = field(default_factory=list)
    min_families: int = 2
    client_for: object = None  # (setup, endpoint, base_url) -> ModelClient
    name: str = "rubric"
    max_turns: int = 12

    def run(self, task_dir: Path, setup: dict, endpoint: dict, harness: dict, base_url: str | None,
            job: str) -> dict:
        task_dir = Path(task_dir)
        rubric = json.loads((task_dir / "rubric.json").read_text())
        request = (task_dir / "instruction.md").read_text()
        script_path = task_dir / "user" / "script.json"
        user = SimulatedUser(json.loads(script_path.read_text()) if script_path.exists() else [])
        family = setup.get("family")
        panel = [j for j in self.judges if not family or j.family != family]
        if len({j.family for j in panel}) < self.min_families:
            return {"outcome": "error", "reward": None, "grading": "judge-panel", "timings": {}, "usage": {},
                    "error": f"rubric: need judges from {self.min_families} families other than {family or 'the setup'}"}
        client = self.client_for(setup, endpoint, base_url)
        messages = [{"role": "user", "content": request}]
        answer = ""
        try:
            for _ in range(self.max_turns):
                answer = client.complete(messages)
                messages.append({"role": "assistant", "content": answer})
                follow_up = user.reply(answer)
                if follow_up is None:
                    break
                messages.append({"role": "user", "content": follow_up})
        except models.Deferred:
            raise
        except Exception as exc:
            return {"outcome": "error", "reward": None, "grading": "judge-panel", "timings": {}, "usage": {},
                    "error": f"answering failed: {type(exc).__name__}: {exc}"[:600]}
        payload = {"request": request, "conversation": messages[:-1], "answer": answer,
                   "criteria": rubric["criteria"], "reference": rubric.get("reference")}
        verdicts = [grade(j, payload, rubric) for j in panel]
        valid = [v for v in verdicts if "error" not in v]
        if any(str(v.get("error", "")).startswith("Deferred") for v in verdicts):
            raise models.Deferred(next(v["error"] for v in verdicts if str(v.get("error", "")).startswith("Deferred")))
        if len({v["family"] for v in valid}) < self.min_families:
            return {"outcome": "error", "reward": None, "grading": "judge-panel", "timings": {}, "usage": {},
                    "judges": verdicts, "error": "rubric: too few valid judge verdicts"}
        met = {}
        for criterion in rubric["criteria"]:
            votes = [v["criteria"][criterion["id"]]["met"] for v in valid]
            met[criterion["id"]] = sum(votes) * 2 > len(votes)
        agreement = sum(len({v["criteria"][c["id"]]["met"] for v in valid}) == 1 for c in rubric["criteria"]) \
            / len(rubric["criteria"])
        reward = round(sum(met.values()) / len(met), 4)
        transcript = {"messages": messages, "verdicts": verdicts}
        return {"outcome": "pass" if all(met.values()) else "fail", "reward": reward, "grading": "judge-panel",
                "criteria_met": met, "judge_agreement": round(agreement, 4), "judges": verdicts,
                "turns": sum(m["role"] == "assistant" for m in messages), "timings": {}, "usage": {},
                "transcript": transcript}


def request(judge: Judge, payload: dict) -> dict:
    body = {"kind": "rubric", "prompt_version": PROMPT_VERSION, "prompt": JUDGE_PROMPT, "model": judge.client.model,
            "family": judge.family, "payload_sha256": canonical_sha(payload)}
    return {**body, "request_sha256": canonical_sha(body)}


def validate(body, criteria: list[dict]) -> dict:
    ids = {c["id"] for c in criteria}
    if not isinstance(body, dict) or not isinstance(body.get("criteria"), dict) or set(body["criteria"]) != ids:
        raise audit.VerdictError(f"rubric verdict must score exactly the criteria {sorted(ids)}")
    for cid, value in body["criteria"].items():
        if not isinstance(value, dict) or not isinstance(value.get("met"), bool):
            raise audit.VerdictError(f"rubric verdict for {cid} needs a boolean 'met'")
    return body


def grade(judge: Judge, payload: dict, rubric: dict) -> dict:
    req = request(judge, payload)
    entry = {"judge": judge.id, "family": judge.family, "request_sha256": req["request_sha256"]}
    try:
        text = judge.client.complete([{"role": "system", "content": JUDGE_PROMPT},
                                      {"role": "user", "content": json.dumps(payload, indent=1)}])
        entry["response_sha256"] = hashlib.sha256(text.encode()).hexdigest()
        return {**entry, **validate(audit.parse_json(text), rubric["criteria"])}
    except models.Deferred as exc:
        return {**entry, "error": f"Deferred: {exc}"}
    except Exception as exc:
        return {**entry, "error": f"{type(exc).__name__}: {exc}"[:600]}
