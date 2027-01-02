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
from urllib.parse import parse_qsl, urlsplit

SCHEMA_PATH = Path(__file__).resolve().parents[2] / ".github/skills/project-information/schema.json"
START = "<!-- project-information:v1 -->"
END = "<!-- /project-information -->"
MAX_BYTES = 60000
CREDENTIAL_PARAMETER = re.compile(
    r"token|secret|signature|credential|password|api.?key|authorization|^auth$|(?:^|[_-])key$|^sig$|^se$",
    re.IGNORECASE,
)


def _credential_parameters(parameters: str) -> bool:
    return any(CREDENTIAL_PARAMETER.search(key) for key, _ in parse_qsl(parameters))


def _time(value: str) -> datetime:
    if not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)", value):
        raise ValueError("use an RFC3339 timestamp with timezone")
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _uri(value: str) -> bool:
    try:
        url = urlsplit(value)
        return bool(url.scheme == "https" and url.hostname and url.username is None
                    and url.password is None and url.port in (None, 443)
                    and not _credential_parameters(url.fragment)
                    and not re.search(r"%(?![0-9A-Fa-f]{2})", value)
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
        for bound in ("minimum", "maximum", "exclusiveMinimum"):
            if bound in rule and (value < rule[bound] if bound == "minimum" else
                                  value > rule[bound] if bound == "maximum" else value <= rule[bound]):
                errors.append(f"{path}: violates {bound} {rule[bound]}")
    if isinstance(value, list):
        if rule.get("uniqueItems") and len({json.dumps(v, sort_keys=True) for v in value}) != len(value):
            errors.append(f"{path}: duplicate values")
        if "items" in rule:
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
    errors.extend(_extension_errors(record, sources, reference))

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


def _extension_errors(record, sources, reference):
    errors = []
    artifacts = {a["id"]: a for a in record["artifacts"]}

    def image(aid, path):
        reference(aid, "artifacts", path)
        if aid in artifacts and not artifacts[aid].get("resource", {}).get("media_type", "").startswith("image/"):
            errors.append(f"{path}: requires an image artifact resource")

    def cycles(edges, path):
        for start in edges:
            seen, current = set(), start
            while current in edges and current is not None:
                if current in seen:
                    errors.append(f"{path}: reference cycle at '{current}'")
                    break
                seen.add(current)
                current = edges[current]

    for group in ("pillars", "checkpoints"):
        for item in record[group]:
            reference(item.get("parent_id"), group, f"$.{group}.{item['id']}.parent_id")
        cycles({item["id"]: item.get("parent_id") for item in record[group]}, f"$.{group}.parent_id")
    visual = record.get("headline_visual")
    if visual is not None:
        image(visual["artifact_id"], "$.headline_visual.artifact_id")
        selected = artifacts.get(visual["artifact_id"], {}).get("resource", {})
        if selected and selected["version"] != visual["version"]:
            errors.append("$.headline_visual.version: must match selected artifact resource version")
        if not visual["alt"].strip():
            errors.append("$.headline_visual.alt: meaningful alternative text required")
        crop = visual.get("crop")
        if crop and (crop["x"] + crop["width"] > 1 or crop["y"] + crop["height"] > 1):
            errors.append("$.headline_visual.crop: rectangle must stay within normalized image bounds")
    for aid, artifact in artifacts.items():
        resource = artifact.get("resource")
        if resource is None:
            continue
        path = f"$.artifacts.{aid}.resource"
        if resource["version"].lower() in ("latest", "head", "main", "master"):
            errors.append(f"{path}.version: mutable aliases are not immutable artifact versions")
        source = sources[artifact["source_id"]] if artifact["source_id"] in sources else None
        if source and not source["revision"]:
            errors.append(f"{path}: versioned resource requires a source revision")
        if resource["availability"]["value"] not in (None, "available", "unavailable"):
            errors.append(f"{path}.availability: expected available, unavailable or unknown/null")
        reference(resource.get("checkpoint_id"), "checkpoints", path + ".checkpoint_id")
        reference(resource.get("derived_from_id"), "artifacts", path + ".derived_from_id")
        if resource.get("thumbnail_artifact_id") is not None:
            image(resource["thumbnail_artifact_id"], path + ".thumbnail_artifact_id")
        for field in ("uri", "viewer_uri", "source_pr"):
            if field in resource and urlsplit(resource[field]).query:
                errors.append(f"{path}.{field}: static artifact links must not contain query credentials or signed URLs")
        if "source_pr" in resource:
            parsed = urlsplit(resource["source_pr"])
            repo = f"https://{parsed.netloc}/" + "/".join(parsed.path.split("/")[1:3])
            if (not re.fullmatch(r"/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/pull/[1-9]\d*", parsed.path)
                    or parsed.fragment or repo not in record["project"]["repositories"]):
                errors.append(f"{path}.source_pr: expected canonical PR in a listed repository")
    for field in ("derived_from_id", "thumbnail_artifact_id"):
        cycles({aid: a.get("resource", {}).get(field) for aid, a in artifacts.items()}, "$.artifacts." + field)
    for field, aid in record.get("preview", {}).items():
        reference(aid, "artifacts", "$.preview." + field)
        if aid in artifacts:
            resource = artifacts[aid].get("resource")
            if not resource:
                errors.append(f"$.preview.{field}: requires a versioned artifact resource")
            elif field == "last_working_artifact_id" and resource["availability"]["value"] != "available":
                errors.append(f"$.preview.{field}: last-working preview requires available evidence")
    for source in sources.values():
        if _credential_parameters(urlsplit(source["uri"]).query):
            errors.append(f"$.sources.{source['id']}.uri: credentials/signed expiring URLs are forbidden")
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
    payload = json.dumps(record, indent=2, ensure_ascii=False, allow_nan=False).replace("<", "\\u003c")
    block = START + "\n```json\n" + payload + "\n```\n" + END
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
    old_artifacts = {a["id"]: a for a in previous["artifacts"]}
    for artifact in record["artifacts"]:
        old = old_artifacts.get(artifact["id"], {}).get("resource")
        if old and (not artifact.get("resource") or any(
                old[key] != artifact["resource"][key] for key in ("version", "uri", "media_type", "access"))):
            raise ValueError("artifact version/URI/type/access identity is immutable; use a new artifact ID")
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
        raw = args.file.read_bytes()
        if len(raw) > MAX_BYTES:
            raise ValueError("input exceeds 60000 UTF-8 bytes")
        text = raw.decode("utf-8")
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
