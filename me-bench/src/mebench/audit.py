"""Multi-model task audit and the admission decision rules.

Prompts, verdict schemas and decision rules are adapted from Michael Bench
``benchmarks/michael/curriculum/automation.py`` (Kerrigan, MIT; prompt version ``mb008-v1``).
Model verdicts gate admission and label findings; they never set a pass/fail score, and
deterministic evidence always wins over them.
"""

from __future__ import annotations

import json
import re
from typing import Any

from mebench.receipts import canonical_sha

PROMPT_VERSION = "mebench-audit-v1 (from mb008-v1)"

AUDIT_PROMPT = """You audit a benchmark task before admission. You see the public
instruction, the hidden verifier (tests) and the oracle solution.
Report, as strict JSON matching the schema, every:
- leakage: the instruction or visible files reveal the oracle or hidden checks;
- untested_requirement: an instruction requirement that no check verifies;
- overspecified_test: a check that rejects behavior the instruction allows;
- contradiction: instruction, checks and oracle disagree.
Cite the exact check id or instruction sentence for each finding. Do not score
any model. Output only JSON: {"findings": [{"kind": ..., "citation": ..., "detail": ...}], "admit": true|false}"""

ADJUDICATE_PROMPT = """A blind solver's artifact failed the hidden checks listed below.
Using only the instruction, decide whether the artifact is a reasonable
solution that the checks wrongly reject (task-caused) or a genuine failure to
meet the instruction (solver-caused). Cite the instruction sentence.
Output only JSON: {"cause": "task"|"solver", "citation": ...}"""

SCHEMAS = {
    "audit": {"findings": list, "admit": bool},
    "adjudication": {"cause": ("task", "solver"), "citation": str},
}
FINDING_KINDS = ("leakage", "untested_requirement", "overspecified_test", "contradiction")
BLOCKING = ("leakage", "contradiction")
ADVISORY = ("untested_requirement", "overspecified_test")


class VerdictError(ValueError):
    pass


def request(kind: str, *, model: str, family: str, payload: dict) -> dict:
    """Frozen, hash-bound model request."""
    prompt = {"audit": AUDIT_PROMPT, "adjudication": ADJUDICATE_PROMPT}[kind]
    body = {"kind": kind, "prompt_version": PROMPT_VERSION, "prompt": prompt, "model": model,
            "family": family, "payload_sha256": canonical_sha(payload)}
    return {**body, "request_sha256": canonical_sha(body)}


def messages(req: dict, payload: dict) -> list[dict]:
    return [{"role": "system", "content": req["prompt"]},
            {"role": "user", "content": json.dumps(payload, indent=1)}]


def parse_json(text: str) -> Any:
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if fence:
        text = fence.group(1)
    start = text.find("{")
    if start < 0:
        raise VerdictError("no JSON object in model response")
    try:
        return json.JSONDecoder().raw_decode(text[start:])[0]
    except json.JSONDecodeError as exc:
        raise VerdictError(f"invalid JSON: {exc}") from exc


def validate_verdict(kind: str, body: Any) -> dict:
    schema = SCHEMAS[kind]
    if not isinstance(body, dict) or set(body) != set(schema):
        raise VerdictError(f"{kind}: verdict fields must be exactly {sorted(schema)}")
    for key, rule in schema.items():
        value = body[key]
        if isinstance(rule, tuple):
            if value not in rule:
                raise VerdictError(f"{kind}.{key}: expected one of {rule}")
        elif not isinstance(value, rule):
            raise VerdictError(f"{kind}.{key}: expected {rule.__name__}")
    if kind == "audit":
        for finding in body["findings"]:
            if not isinstance(finding, dict) or finding.get("kind") not in FINDING_KINDS or not finding.get("citation"):
                raise VerdictError("audit finding needs a known kind and a citation")
    return body


def decide(*, mechanical: dict, deterministic: list[dict], audits: list[dict], min_families: int = 2,
           blind: dict | None = None) -> dict:
    """Fixed gate rules over the receipt's evidence.

    ``audits``: [{"source", "family", "findings": [...]} | {"error": ...}] from model auditors and
    ``harbor check``. ``blind``: {"status": "not_configured"} or {"results": [{"passed", "adjudication"}]}.
    """
    if mechanical.get("environment_error"):
        return {"state": "error", "reasons": [mechanical["environment_error"]]}
    if mechanical.get("reasons"):
        return {"state": "rejected", "reasons": list(mechanical["reasons"])}
    hard = sorted({f["kind"] for f in deterministic if f["kind"] in BLOCKING + ADVISORY})
    if any(f["kind"] in BLOCKING for f in deterministic):
        return {"state": "rejected", "reasons": [f"deterministic:{k}" for k in hard]}
    valid = [a for a in audits if "error" not in a]
    findings = [f for a in valid for f in a["findings"]]
    blocking = sorted({f["kind"] for f in findings if f["kind"] in BLOCKING})
    if blocking:
        return {"state": "rejected", "reasons": blocking}
    results = (blind or {}).get("results")
    if results is not None:
        if any(not b["passed"] and (b.get("adjudication") or {}).get("cause") == "task" for b in results):
            return {"state": "rejected", "reasons": ["tests reject a reasonable blind solution"]}
        if any(not b["passed"] and b.get("adjudication") is None for b in results):
            return {"state": "provisional", "reasons": ["blind failure awaiting adjudication"]}
    elif (blind or {}).get("status") == "required":
        return {"state": "provisional", "reasons": ["blind solve required but not run"]}
    families = {a["family"] for a in valid}
    if len(families) < min_families:
        return {"state": "provisional",
                "reasons": [f"need audits from {min_families} model families, have {len(families)}"]}
    advisory = sorted({f["kind"] for f in findings + deterministic if f["kind"] in ADVISORY})
    if advisory:
        return {"state": "admitted_with_findings", "reasons": advisory}
    return {"state": "admitted", "reasons": []}
