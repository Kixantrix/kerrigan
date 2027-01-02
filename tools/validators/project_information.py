#!/usr/bin/env python3
"""Offline project-information v1 validation and issue-body preservation."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

SCHEMA_PATH = Path(__file__).resolve().parents[2] / ".github/skills/project-information/schema.json"
START = "<!-- project-information:v1 -->"
END = "<!-- /project-information -->"
MAX_BYTES = 60000


def _time(value: str) -> datetime:
    if not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:\d\d)", value):
        raise ValueError("use an RFC3339 timestamp with timezone")
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _uri(value: str) -> bool:
    try:
        url = urlsplit(value)
        return bool(url.scheme == "https" and url.hostname and url.username is None
                    and url.password is None and url.port in (None, 443)
                    and not re.search(r"[\s\\<>]", value))
    except ValueError:
        return False


def _schema_errors(value, rule, root, path="$"):
    if "$ref" in rule:
        rule = root["$defs"][rule["$ref"].split("/")[-1]]
    types = rule.get("type", [])
    types = [types] if isinstance(types, str) else types
    matches = {"object": isinstance(value, dict), "array": isinstance(value, list),
               "string": isinstance(value, str), "number": type(value) in (int, float),
               "null": value is None}
    if types and not any(matches[t] for t in types):
        return [f"{path}: expected {' or '.join(types)}"]
    errors = []
    if "const" in rule and (type(value) is not type(rule["const"]) or value != rule["const"]):
        errors.append(f"{path}: expected version {rule['const']}")
    if "enum" in rule and value not in rule["enum"]:
        errors.append(f"{path}: expected one of {rule['enum']}")
    if isinstance(value, dict):
        for key in rule.get("required", []):
            if key not in value:
                errors.append(f"{path}.{key}: required")
        for key, item in value.items():
            if key not in rule.get("properties", {}):
                errors.append(f"{path}.{key}: unexpected field")
            else:
                errors.extend(_schema_errors(item, rule["properties"][key], root, f"{path}.{key}"))
    if isinstance(value, (str, list)):
        low, high = ("minLength", "maxLength") if isinstance(value, str) else ("minItems", "maxItems")
        if len(value) < rule.get(low, 0) or len(value) > rule.get(high, MAX_BYTES):
            errors.append(f"{path}: length outside {rule.get(low, 0)}..{rule.get(high, MAX_BYTES)}")
    if isinstance(value, str):
        if "pattern" in rule and not re.fullmatch(rule["pattern"], value):
            errors.append(f"{path}: does not match required pattern {rule['pattern']}")
        if rule.get("format") == "uri" and not _uri(value):
            errors.append(f"{path}: expected absolute HTTPS URI without credentials")
        if rule.get("format") == "date-time":
            try:
                _time(value)
            except ValueError:
                errors.append(f"{path}: expected RFC3339 timestamp with timezone")
    if type(value) in (int, float):
        try:
            finite = math.isfinite(value)
        except OverflowError:
            finite = False
        if not finite:
            errors.append(f"{path}: number must be finite and representable as binary64")
    if isinstance(value, list):
        if rule.get("uniqueItems") and len({json.dumps(v, sort_keys=True) for v in value}) != len(value):
            errors.append(f"{path}: duplicate values")
        for i, item in enumerate(value):
            errors.extend(_schema_errors(item, rule["items"], root, f"{path}[{i}]"))
    return errors


def validate_record(record) -> list[str]:
    """Return actionable structural and semantic errors; stale claims are valid."""
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    errors = _schema_errors(record, schema, schema)
    if errors:
        return errors
    if len(json.dumps(record, ensure_ascii=False).encode("utf-8")) > MAX_BYTES:
        errors.append("$: record exceeds 60000 UTF-8 bytes")
    groups = ["sources", "pillars", "checkpoints", "blockers", "actions", "metrics", "artifacts"]
    ids = {}
    for group in groups:
        ids[group] = {item["id"] for item in record[group]}
        if len(ids[group]) != len(record[group]):
            errors.append(f"$.{group}: duplicate IDs")
    project = record["project"]
    tracking = urlsplit(project["tracking_issue"])
    repo_uri = f"https://{tracking.netloc}/" + "/".join(tracking.path.split("/")[1:3])
    repo_path = r"/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+"
    if not re.fullmatch(repo_path + r"/issues/[1-9]\d*", tracking.path) or tracking.query or tracking.fragment:
        errors.append("$.project.tracking_issue: expected canonical repository issue URL")
    if repo_uri not in project["repositories"]:
        errors.append("$.project.tracking_issue: repository must be listed in project.repositories")
    for uri in project["repositories"]:
        parsed = urlsplit(uri)
        if (not re.fullmatch(repo_path, parsed.path) or parsed.query or parsed.fragment
                or any(segment in (".", "..") for segment in parsed.path.split("/")[1:])):
            errors.append("$.project.repositories: expected canonical repository URLs")
    updated = _time(record["updated_at"])
    sources = {s["id"]: s for s in record["sources"]}
    for source in sources.values():
        if _time(source["observed_at"]) > updated:
            errors.append(f"$.sources.{source['id']}: observed_at exceeds updated_at")

    def reference(value, group, path):
        if value is not None and value not in ids[group]:
            errors.append(f"{path}: unknown {group} ID '{value}'")

    reference(record["next_checkpoint_id"], "checkpoints", "$.next_checkpoint_id")
    for item in record["checkpoints"]:
        reference(item["pillar_id"], "pillars", f"$.checkpoints.{item['id']}.pillar_id")
    for item in record["actions"]:
        reference(item["checkpoint_id"], "checkpoints", f"$.actions.{item['id']}.checkpoint_id")
    for item in record["artifacts"]:
        reference(item["source_id"], "sources", f"$.artifacts.{item['id']}.source_id")

    def claims(value, path="$"):
        if isinstance(value, dict):
            if "assurance" in value:
                observed = _time(value["observed_at"])
                if observed > updated or _time(value["review_after"]) < observed:
                    errors.append(f"{path}: require observed_at <= updated_at and review_after >= observed_at")
                if (value["assurance"] == "unknown") != (value["value"] is None):
                    errors.append(f"{path}: unknown requires null value; reported/verified require a value")
                if value["assurance"] != "unknown" and not value["source_ids"]:
                    errors.append(f"{path}: reported/verified require source evidence")
                for sid in value["source_ids"]:
                    reference(sid, "sources", f"{path}.source_ids")
                    if sid in sources:
                        source = sources[sid]
                        if _time(source["observed_at"]) > observed:
                            errors.append(f"{path}: source observation exceeds claim observation")
                        if value["assurance"] == "verified" and not source["revision"]:
                            errors.append(f"{path}: verified evidence requires a source revision")
            for key, item in value.items():
                claims(item, f"{path}.{key}")
        elif isinstance(value, list):
            for i, item in enumerate(value):
                claims(item, f"{path}[{i}]")
    claims(record)
    return errors


def body_digest(body: str) -> str:
    """Digest the entire unmodified raw body, including human prose."""
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key '{key}'")
        result[key] = value
    return result


def _span(body: str):
    if len(body.encode("utf-8")) > MAX_BYTES:
        raise ValueError("issue body exceeds 60000 UTF-8 bytes")
    if body.count("<!-- project-information") != 1 or body.count("<!-- /project-information") != 1:
        raise ValueError("expected exactly one project-information v1 block")
    match = re.search(r"(?m)^" + re.escape(START) + r"\r?\n```json\r?\n(.*?)\r?\n```\r?\n" + re.escape(END) + r"(?=\r?$)", body, re.S)
    if not match:
        raise ValueError("malformed or unsupported project-information block")
    return match


def extract_record(body: str, *, issue_url: str | None = None) -> dict:
    """Extract exactly one validated v1 record from raw issue Markdown."""
    record = json.loads(_span(body).group(1), object_pairs_hook=_pairs)
    errors = validate_record(record)
    if errors:
        raise ValueError("\n".join(errors))
    if issue_url is not None and record["project"]["tracking_issue"] != issue_url:
        raise ValueError("record tracking_issue does not match containing issue")
    return record


def render_block(record: dict) -> str:
    errors = validate_record(record)
    if errors:
        raise ValueError("\n".join(errors))
    block = START + "\n```json\n" + json.dumps(record, indent=2, ensure_ascii=False, allow_nan=False) + "\n```\n" + END
    if len(block.encode("utf-8")) > MAX_BYTES:
        raise ValueError("rendered block exceeds 60000 UTF-8 bytes")
    return block


def replace_record(current_body: str, record: dict, *, expected_digest: str) -> str:
    """Prepare an offline replacement; not an atomic GitHub write operation."""
    if body_digest(current_body) != expected_digest:
        raise ValueError("stale issue body: re-read and reconcile before updating")
    previous = extract_record(current_body)
    block = render_block(record)
    if previous["project"] != record.get("project"):
        raise ValueError("project identity/ownership/repositories are immutable during update")
    if _time(record["updated_at"]) < _time(previous["updated_at"]):
        raise ValueError("updated_at must not move backwards")
    match = _span(current_body)
    result = current_body[:match.start()] + block + current_body[match.end():]
    extract_record(result)
    return result


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help="offline JSON record or raw issue body")
    parser.add_argument("--issue-body", action="store_true")
    args = parser.parse_args(argv)
    try:
        text = args.file.read_text(encoding="utf-8")
        if len(text.encode("utf-8")) > MAX_BYTES:
            raise ValueError("input exceeds 60000 UTF-8 bytes")
        record = extract_record(text) if args.issue_body else json.loads(text, object_pairs_hook=_pairs)
        errors = validate_record(record)
        if errors:
            raise ValueError("\n".join(errors))
    except (OSError, ValueError) as exc:
        print(f"project-information: {exc}")
        return 1
    print("project-information: valid v1 record (freshness and evidence authenticity not attested)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
