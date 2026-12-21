"""Admission receipts: hashed JSON sidecars (``mebench-admission.json``) bound to a task's content hash."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path
from typing import Any

from mebench import harbor_task

FILE = "mebench-admission.json"
SCHEMA = "mebench.admission/v1"
ADMITTED = ("admitted", "admitted_with_findings")


def canonical_sha(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def build(task_dir: Path, *, mechanical: dict, executor: str, deterministic: list | None = None,
          harbor_check: dict | None = None, harbor_lint: dict | None = None, audits: list | None = None,
          blind: dict | None = None, decision: dict | None = None, config_sha256: str | None = None) -> dict:
    meta = harbor_task.read_toml(task_dir)
    receipt = {
        "schema": SCHEMA,
        "task": meta.get("task", {}).get("name", Path(task_dir).name),
        "version": meta.get("metadata", {}).get("mebench", {}).get("version"),
        "task_sha256": harbor_task.content_hash(task_dir),
        "created_at": now(),
        "executor": executor,
        "config_sha256": config_sha256,
        "mechanical": mechanical,
        "deterministic": deterministic or [],
        "harbor_check": harbor_check,
        "harbor_lint": harbor_lint,
        "audits": audits or [],
        "blind": blind or {"status": "not_configured"},
        "decision": decision or ({"state": "provisional", "reasons": ["model gates pending"]}
                                 if mechanical.get("passed") else
                                 {"state": "rejected", "reasons": mechanical.get("reasons", [])}),
    }
    return seal(receipt)


def seal(receipt: dict) -> dict:
    body = {k: v for k, v in receipt.items() if k != "receipt_sha256"}
    return {**body, "receipt_sha256": canonical_sha(body)}


def verify(receipt: dict) -> bool:
    return receipt.get("receipt_sha256") == canonical_sha({k: v for k, v in receipt.items() if k != "receipt_sha256"})


def write(task_dir: Path, receipt: dict) -> Path:
    path = Path(task_dir) / FILE
    path.write_text(json.dumps(receipt, indent=1, sort_keys=True) + "\n")
    return path


def read(task_dir: Path) -> dict | None:
    path = Path(task_dir) / FILE
    return json.loads(path.read_text()) if path.exists() else None


def current(task_dir: Path) -> dict | None:
    """The stored receipt if it is intact and still matches the task's content."""
    receipt = read(task_dir)
    if receipt and verify(receipt) and receipt.get("task_sha256") == harbor_task.content_hash(task_dir):
        return receipt
    return None
