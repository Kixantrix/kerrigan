"""Public evals through Harbor's dataset registry (ME-008), run beside private tasks, never pooled.

``harbor download <dataset@version> -o <dir>`` (harbor 0.28.0, export mode) writes
``<dir>/<dataset>/<task>/``; tasks are copied into the task store with ``[metadata.mebench]`` appended
(``source = "public-eval"``, ``privacy = "public"``, ``split = "held-out"``). A stable, hash-ordered
subset keeps cost bounded. Public tasks run without a Me-bench admission receipt (they are reviewed
upstream) unless one exists; the report keeps them in their own section.
"""

from __future__ import annotations

import fnmatch
import hashlib
import shutil
import subprocess
import tempfile
import tomllib
from pathlib import Path

from mebench import tasks

PUBLIC_PREFIX = "public-"


def _slug(text: str) -> str:
    import re
    return re.sub(r"[^a-z0-9._-]+", "-", text.lower()).strip("-")[:80]


def metadata_block(dataset: str, work_type: str) -> str:
    return ("\n[metadata.mebench]\n"
            f'work_type = "{work_type}"\nsplit = "held-out"\nversion = 1\nsource = "public-eval"\n'
            'privacy = "public"\n\n[metadata.mebench.provenance]\n'
            f'source_repo = "{dataset}"\nadapter = "{dataset}"\n')


def import_dir(source: Path, store: Path, dataset: str, *, work_type: str = "public", limit: int | None = None,
               include: list[str] | None = None) -> dict:
    """Copy Harbor task dirs found under ``source`` into ``store`` with Me-bench metadata."""
    found = sorted({p.parent for p in Path(source).rglob("task.toml")})
    if include:
        found = [d for d in found if any(fnmatch.fnmatch(d.name, pattern) for pattern in include)]
    found.sort(key=lambda d: hashlib.sha256(f"{dataset}/{d.name}".encode()).hexdigest())
    if limit:
        found = found[:limit]
    report = {"dataset": dataset, "imported": [], "rejected": []}
    store.mkdir(parents=True, exist_ok=True)
    for task_dir in found:
        target = store / f"{PUBLIC_PREFIX}{_slug(dataset.split('@')[0])}-{_slug(task_dir.name)}"
        text = (task_dir / "task.toml").read_text()
        try:
            existing = tomllib.loads(text)
            if "mebench" in existing.get("metadata", {}):
                raise ValueError("already has [metadata.mebench]")
            if isinstance(existing.get("metadata"), dict) and "metadata = " in text:
                raise ValueError("inline [metadata] table; cannot append a sub-table")
            merged = text.rstrip("\n") + "\n" + metadata_block(dataset, work_type)
            tomllib.loads(merged)
        except (ValueError, tomllib.TOMLDecodeError) as exc:
            report["rejected"].append({"task": task_dir.name, "reason": str(exc)[:200]})
            continue
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(task_dir, target, symlinks=True)
        (target / "task.toml").write_text(merged)
        tasks.load_task(target)
        report["imported"].append(target.name)
    return report


def download(harbor: str, dataset: str, dest: Path, timeout: int = 3600) -> Path:
    dest.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run([harbor, "download", dataset, "-o", str(dest), "--export"], capture_output=True, text=True,
                          timeout=timeout)
    if proc.returncode:
        raise RuntimeError(f"harbor download {dataset} failed: {(proc.stderr or proc.stdout)[-600:]}")
    return dest


def import_dataset(harbor: str, dataset: str, store: Path, **kwargs) -> dict:
    with tempfile.TemporaryDirectory(prefix="mebench-public-") as tmp:
        return import_dir(download(harbor, dataset, Path(tmp)), store, dataset, **kwargs)
