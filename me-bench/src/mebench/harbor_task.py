"""Write and read Harbor task directories (task.toml schema 1.4).

Layout written here::

    <task>/instruction.md
    <task>/task.toml                    [metadata.mebench] carries Me-bench metadata
    <task>/environment/Dockerfile       from an environment builder
    <task>/environment/repo.tar.gz      base tree (vendored: no network needed to build the source)
    <task>/solution/solve.sh            applies solution.patch (Harbor's ``oracle`` agent runs it)
    <task>/solution/solution.patch
    <task>/tests/test.sh                copies hidden tests in, runs them, writes /logs/verifier/reward.txt
    <task>/tests/files/...              hidden test files (the PR's test changes)
"""

from __future__ import annotations

import hashlib
import json
import tomllib
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "1.4"
SIDE_FILES = {"mebench-admission.json"}  # Me-bench sidecars: not part of the task content hash


def _toml_value(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return repr(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, list):
        return "[" + ", ".join(_toml_value(v) for v in value) + "]"
    raise TypeError(f"unsupported TOML value: {value!r}")


def dumps_toml(data: dict[str, Any]) -> str:
    """Minimal TOML writer for the shapes Me-bench writes (scalars, lists, nested tables)."""
    lines: list[str] = []

    def table(prefix: str, body: dict[str, Any]) -> None:
        scalars = {k: v for k, v in body.items() if not isinstance(v, dict)}
        tables = {k: v for k, v in body.items() if isinstance(v, dict)}
        if prefix and (scalars or not tables):
            lines.extend(["", f"[{prefix}]"])
        for key, value in scalars.items():
            if value is not None:
                lines.append(f"{key} = {_toml_value(value)}")
        for key, value in tables.items():
            table(f"{prefix}.{key}" if prefix else key, value)

    table("", data)
    return "\n".join(lines).lstrip("\n") + "\n"


def content_hash(task_dir: Path) -> str:
    """sha256 over (relative path, bytes) of every task file except Me-bench sidecars."""
    digest = hashlib.sha256()
    for path in sorted(p for p in Path(task_dir).rglob("*") if p.is_file()):
        rel = path.relative_to(task_dir).as_posix()
        if rel in SIDE_FILES or "__pycache__/" in rel or rel.endswith((".pyc", ".pyo")):
            continue
        digest.update(rel.encode() + b"\0" + hashlib.sha256(path.read_bytes()).hexdigest().encode() + b"\n")
    return digest.hexdigest()


def read_toml(task_dir: Path) -> dict[str, Any]:
    return tomllib.loads((Path(task_dir) / "task.toml").read_text(encoding="utf-8"))


def write_executable(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    path.chmod(0o755)


SOLVE_SH = """#!/bin/bash
# Oracle: apply the merged non-test change. Harbor's `oracle` agent runs this inside the environment.
set -euo pipefail
APP="${MEBENCH_APP:-/app}"
SOLUTION="${MEBENCH_SOLUTION:-/solution}"
cd "$APP"
git apply --whitespace=nowarn "$SOLUTION/solution.patch" || patch -p1 --forward < "$SOLUTION/solution.patch"
"""

TEST_SH = """#!/bin/bash
# Verifier: overlay the hidden tests, run them, write a binary reward.
set -u
APP="${{MEBENCH_APP:-/app}}"
TESTS="${{MEBENCH_TESTS:-/tests}}"
LOGS="${{MEBENCH_LOGS:-/logs}}"
mkdir -p "$LOGS/verifier"
cd "$APP"
{deletions}if [ -d "$TESTS/files" ]; then cp -R "$TESTS/files/." "$APP/"; fi
( {test_cmd} ) > "$LOGS/verifier/test-output.txt" 2>&1
status=$?
if [ "$status" -eq 0 ]; then echo 1 > "$LOGS/verifier/reward.txt"; else echo 0 > "$LOGS/verifier/reward.txt"; fi
exit 0
"""


def test_script(test_cmd: str, deleted: list[str]) -> str:
    deletions = "".join(f"rm -f {json.dumps(p)}\n" for p in deleted)
    return TEST_SH.format(test_cmd=test_cmd, deletions=deletions)
