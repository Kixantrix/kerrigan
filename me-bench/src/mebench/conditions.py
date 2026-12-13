"""Frozen run conditions: everything that defines a setup, hashed, so results are never pooled across changes."""

from __future__ import annotations

import copy
from typing import Any

from mebench import __version__
from mebench.receipts import canonical_sha


def resolve(profile: dict, setup_id: str) -> dict[str, Any]:
    setup = next(s for s in profile["setups"] if s["id"] == setup_id)
    endpoint = next(e for e in profile["endpoints"] if e["id"] == setup["endpoint"])
    harness = next(h for h in profile["harnesses"] if h["id"] == setup["harness"])
    hardware = next((h for h in profile.get("hardware", []) if h["id"] == endpoint.get("hardware")), None)
    return {"setup": setup, "endpoint": endpoint, "harness": harness, "hardware": hardware}


def freeze(profile: dict, setup_id: str, *, tasks: dict[str, str], tools: dict[str, str] | None = None) -> dict:
    """Condition record for one setup. ``tasks``: {task name: content sha256}. Secrets are only env var names."""
    parts = copy.deepcopy(resolve(profile, setup_id))
    hardware = parts["hardware"]
    if hardware:
        hardware.pop("economics", None)  # prices feed the report, not the measured condition
    setup = parts["setup"]
    setup.pop("price", None)
    condition = {
        "schema": "mebench.condition/v1",
        "profile": profile["profile"]["name"],
        "setup_id": setup_id,
        "model": setup["model"],
        "recipe": setup.get("recipe"),
        "sampling_profile": setup.get("sampling_profile"),
        "sampling": setup.get("sampling", {}),
        "limits": setup.get("limits", {}),
        "concurrency": setup.get("concurrency", 1),
        "endpoint": parts["endpoint"],
        "harness": parts["harness"],
        "hardware": hardware,
        "disclosures": setup.get("disclosures", []),
        "tasks": dict(sorted(tasks.items())),
        "tools": {"me-bench": __version__, **(tools or {})},
    }
    return {**condition, "condition_sha256": canonical_sha(condition)}
