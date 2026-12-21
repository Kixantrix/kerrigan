"""Load and validate a Me-bench setups profile (``setups.yaml``).

Validation has two layers: the JSON schema (shape) and semantic checks the
schema can't express (unique ids, resolvable references, no inline secrets,
local-only fields on local endpoints).
"""

from __future__ import annotations

import json
import re
from importlib import resources
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator

SECRET_NAME = re.compile(r"(KEY|TOKEN|SECRET|PASSWORD|PASSWD|CREDENTIAL)", re.IGNORECASE)
ENV_REF = re.compile(r"^\$\{[A-Z_][A-Z0-9_]*\}$")


class ConfigError(ValueError):
    """A profile failed validation; ``errors`` lists every problem found."""

    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("invalid setups profile:\n  - " + "\n  - ".join(errors))


def schema() -> dict[str, Any]:
    return json.loads(resources.files("mebench.schemas").joinpath("setups.schema.json").read_text())


def example_text(name: str = "setups.example.yaml") -> str:
    return resources.files("mebench.examples").joinpath(name).read_text()


def error_path(error) -> str:
    return "/".join(str(p) for p in error.absolute_path) or "<root>"


def schema_errors(data: Any) -> list[str]:
    validator = Draft202012Validator(schema())
    return [f"{error_path(e)}: {e.message}" for e in sorted(validator.iter_errors(data), key=lambda e: list(e.absolute_path))]


def semantic_errors(data: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    ids: dict[str, set[str]] = {}
    for section in ("hardware", "endpoints", "harnesses", "setups"):
        seen: set[str] = set()
        for item in data.get(section, []):
            if item["id"] in seen:
                errors.append(f"{section}: duplicate id '{item['id']}'")
            seen.add(item["id"])
        ids[section] = seen

    hardware = {h["id"]: h for h in data.get("hardware", [])}
    endpoints = {e["id"]: e for e in data.get("endpoints", [])}
    recipes: dict[str, dict[str, Any]] = {}

    for e in data.get("endpoints", []):
        if "hardware" in e and e["hardware"] not in ids["hardware"]:
            errors.append(f"endpoints/{e['id']}: unknown hardware '{e['hardware']}'")
        if e["kind"] == "cloud" and ("hardware" in e or "runtime" in e):
            errors.append(f"endpoints/{e['id']}: cloud endpoints take no hardware or runtime")

    for h in data.get("harnesses", []):
        for name, value in h.get("agent_env", {}).items():
            if SECRET_NAME.search(name) and not ENV_REF.match(value):
                errors.append(f"harnesses/{h['id']}/agent_env/{name}: secrets must be a ${{VAR}} reference, not a literal")

    for s in data.get("setups", []):
        where = f"setups/{s['id']}"
        endpoint = endpoints.get(s["endpoint"])
        if endpoint is None:
            errors.append(f"{where}: unknown endpoint '{s['endpoint']}'")
        if s["harness"] not in ids["harnesses"]:
            errors.append(f"{where}: unknown harness '{s['harness']}'")
        price = s.get("price")
        if endpoint is not None and price is not None:
            if price["mode"] == "hardware":
                if endpoint["kind"] != "local":
                    errors.append(f"{where}: price mode 'hardware' needs a local endpoint")
                elif "economics" not in hardware.get(endpoint.get("hardware"), {}):
                    errors.append(f"{where}: price mode 'hardware' needs economics on hardware '{endpoint['hardware']}'")
        limits = s.get("limits", {})
        if {"input_tokens", "output_tokens", "context_tokens"} <= limits.keys():
            if limits["input_tokens"] + limits["output_tokens"] > limits["context_tokens"]:
                errors.append(f"{where}: input_tokens + output_tokens exceeds context_tokens")
        served = (endpoint or {}).get("runtime", {}).get("server_context_tokens")
        if served and limits.get("context_tokens", 0) > served:
            errors.append(f"{where}: context_tokens {limits['context_tokens']} exceeds the server's {served}")
        if endpoint is not None and endpoint["kind"] == "local" and "recipe" not in s:
            errors.append(f"{where}: setups on local endpoints need a recipe (weights, quant) so results are reproducible")
        recipe = s.get("recipe")
        if recipe is not None:
            first = recipes.setdefault(recipe["id"], recipe)
            if first != recipe:
                errors.append(f"{where}: recipe '{recipe['id']}' differs from an earlier setup's recipe with the same id")
    setups = {s["id"]: s for s in data.get("setups", [])}
    for section, field in (("admission", "auditors"), ("attribution", "attributors"), ("rubric", "judges")):
        for judge in data.get(section, {}).get(field, []):
            if judge not in setups:
                errors.append(f"{section}/{field}: unknown setup '{judge}'")
            elif "family" not in setups[judge]:
                errors.append(f"{section}/{field}: setup '{judge}' needs a family")
    return errors


def validate(data: Any) -> dict[str, Any]:
    errors = schema_errors(data)
    if not errors:
        errors = semantic_errors(data)
    if errors:
        raise ConfigError(errors)
    return data


def load(path: str | Path) -> dict[str, Any]:
    text = Path(path).read_text(encoding="utf-8")
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise ConfigError([f"YAML parse error: {exc}"]) from exc
    return validate(data)
