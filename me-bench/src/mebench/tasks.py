"""Me-bench metadata on Harbor tasks (``[metadata.mebench]`` in ``task.toml``)."""

from __future__ import annotations

import json
import tomllib
from importlib import resources
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from mebench.config import ConfigError, error_path

EXPORTABLE_SPLITS = ("train", "dev")


def schema() -> dict[str, Any]:
    return json.loads(resources.files("mebench.schemas").joinpath("task-metadata.schema.json").read_text())


def validate_metadata(meta: Any) -> dict[str, Any]:
    errors = [f"{error_path(e)}: {e.message}" for e in Draft202012Validator(schema()).iter_errors(meta)]
    if errors:
        raise ConfigError(errors)
    return meta


def load_task(task_dir: str | Path) -> dict[str, Any]:
    """Return the validated me-bench metadata of a Harbor task directory."""
    toml_path = Path(task_dir) / "task.toml"
    data = tomllib.loads(toml_path.read_text(encoding="utf-8"))
    meta = data.get("metadata", {}).get("mebench")
    if meta is None:
        raise ConfigError([f"{toml_path}: missing [metadata.mebench]"])
    return validate_metadata(meta)


def exportable(meta: dict[str, Any]) -> bool:
    """Whether a task may leave the bench as training data. Held-out tasks never do."""
    return meta["split"] in EXPORTABLE_SPLITS
