#!/usr/bin/env python3
"""Offline, explicitly pinned project-information bundle installation."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile


SKILL = ".github/skills/project-information"
FILES = tuple(f"{SKILL}/{name}" for name in
              ("SKILL.md", "schema.json", "coverage.md", "example.json",
               "real-project.md", "real-project.json", "real-project-issue.md")) + (
    "tools/validators/project_information.py",
)
RECEIPT = f"{SKILL}/install-manifest.json"
UPSTREAM = "https://github.com/Kixantrix/kerrigan"


class InstallError(ValueError):
    """Invalid input or a conflict requiring maintainer action."""


def digest(data):
    return hashlib.sha256(data).hexdigest()


def git(root, *args):
    result = subprocess.run(
        ["git", "-C", str(root), *args], capture_output=True, check=False,
        env={**os.environ, "GIT_NO_REPLACE_OBJECTS": "1", "GIT_NO_LAZY_FETCH": "1",
             "GIT_ALLOW_PROTOCOL": "", "GIT_TERMINAL_PROMPT": "0"},
    )
    if result.returncode:
        raise InstallError(f"git {' '.join(args)}: {result.stderr.decode(errors='replace').strip()}")
    return result.stdout


def safe_path(root, relative):
    path = root
    for part in Path(relative).parts:
        path = path / part
        if path.is_symlink():
            raise InstallError(f"symlink is not allowed: {path}")
        expected = path.is_file() if path == root / relative else path.is_dir()
        if path.exists() and not expected:
            raise InstallError(f"expected directory/regular file: {path}")
    return path


def worktree(directory):
    raw = Path(directory)
    if not raw.is_absolute():
        raw = Path.cwd() / raw
    path = Path(raw.anchor)
    # Check each supplied prefix before abspath can erase symlink/.. traversal.
    for part in raw.parts[1:]:
        path = path / part
        if path.is_symlink():
            raise InstallError(f"symlink worktree path is not allowed: {path}")
    absolute = Path(os.path.abspath(raw))
    if not absolute.is_dir():
        raise InstallError(f"worktree directory does not exist: {absolute}")
    top = Path(os.fsdecode(git(absolute, "rev-parse", "--show-toplevel")).strip()).resolve()
    if top != absolute:
        raise InstallError(f"target/source must be the git worktree root: {top}")
    return absolute


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InstallError(f"duplicate manifest key: {key}")
        result[key] = value
    return result


def validate_manifest(value):
    if not isinstance(value, dict) or set(value) != {
        "format", "component", "upstream", "revision", "files",
    }:
        raise InstallError("manifest must contain only format, component, upstream, revision, files")
    if type(value["format"]) is not int or value["format"] != 1:
        raise InstallError("unsupported manifest format")
    if value["component"] != "project-information" or value["upstream"] != UPSTREAM:
        raise InstallError("manifest component/upstream must identify canonical Kerrigan project-information")
    if not isinstance(value["revision"], str) or not re.fullmatch(r"[0-9a-f]{40}", value["revision"]):
        raise InstallError("revision must be a full lowercase 40-character commit SHA, not main/latest")
    files = value["files"]
    if not isinstance(files, dict) or set(files) != set(FILES):
        raise InstallError("manifest files must exactly match the allowlisted skill/schema/helper bundle")
    for path, hash_value in files.items():
        if not isinstance(hash_value, str) or not re.fullmatch(r"[0-9a-f]{64}", hash_value):
            raise InstallError(f"invalid SHA-256 for {path}")
    return value


def load_manifest(path):
    try:
        return validate_manifest(json.loads(path.read_bytes(), object_pairs_hook=unique_object))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise InstallError(f"cannot read manifest {path}: {exc}") from exc


def pinned_bundle(source, revision):
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise InstallError("revision must be a full lowercase commit SHA")
    if git(source, "rev-parse", f"{revision}^{{commit}}").decode().strip() != revision:
        raise InstallError("revision is not an exact commit")
    bundle = {}
    for path in FILES:
        entry = git(source, "ls-tree", revision, "--", path).decode().strip().split()
        if len(entry) < 4 or entry[:2] != ["100644", "blob"]:
            raise InstallError(f"pinned source must be a non-executable regular file: {path}")
        bundle[path] = git(source, "show", f"{revision}:{path}")
    return bundle


def make_manifest(source, revision):
    return {
        "format": 1, "component": "project-information", "upstream": UPSTREAM,
        "revision": revision,
        "files": {path: digest(data) for path, data in pinned_bundle(source, revision).items()},
    }


def encoded(manifest):
    return (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()


def snapshot(root, paths):
    return {path: safe_path(root, path).read_bytes() if safe_path(root, path).exists()
            else None for path in paths}


def check_conflicts(previous, current):
    for path in FILES:
        data = current[path]
        if previous is None:
            if data is not None:
                raise InstallError(f"unmanaged file: {path}; review/adopt manually, never overwrite")
        elif data is None or digest(data) != previous["files"][path]:
            raise InstallError(f"local modification/missing installed file: {path}; reconcile before update")


def atomic_write(path, data, mode=0o644):
    descriptor, temporary = tempfile.mkstemp(prefix=".pi-write-", dir=path.parent)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(temporary, mode)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def apply_bundle(root, bundle, before):
    created = []
    written = []
    modes = {}
    try:
        for relative, data in bundle.items():
            path = safe_path(root, relative)
            missing = []
            parent = path.parent
            while not parent.exists():
                missing.append(parent)
                parent = parent.parent
            for directory in reversed(missing):
                directory.mkdir()
                created.append(directory)
            if path.exists():
                modes[relative] = stat.S_IMODE(path.stat().st_mode)
            atomic_write(path, data, modes.get(relative, 0o644))
            written.append(relative)
    except (OSError, InstallError) as exc:
        failures = []
        for relative in reversed(written):
            try:
                path = safe_path(root, relative)
                if before[relative] is None:
                    path.unlink()
                else:
                    atomic_write(path, before[relative], modes[relative])
            except (OSError, InstallError) as rollback:
                failures.append(f"{relative}: {rollback}")
        for directory in reversed(created):
            try:
                directory.rmdir()
            except OSError as rollback:
                failures.append(f"{directory}: {rollback}")
        detail = "; rollback incomplete: " + "; ".join(failures) if failures else "; rolled back"
        raise InstallError(f"bundle write failed: {exc}{detail}") from exc


def install(source_dir, target_dir, manifest, apply=False):
    manifest = validate_manifest(manifest)
    source, target = worktree(source_dir), worktree(target_dir)
    if source == target:
        raise InstallError("source and target must be different worktrees")
    bundle = pinned_bundle(source, manifest["revision"])
    for path, data in bundle.items():
        if digest(data) != manifest["files"][path]:
            raise InstallError(f"source manifest integrity mismatch: {path}")
        source_path = safe_path(source, path)
        if not source_path.exists() or source_path.read_bytes() != data:
            raise InstallError(f"source checkout does not match pinned bytes: {path}")
    before = snapshot(target, (*FILES, RECEIPT))
    previous = load_manifest(safe_path(target, RECEIPT)) if before[RECEIPT] is not None else None
    check_conflicts(previous, before)
    bundle[RECEIPT] = encoded(manifest)
    changes = {path: data for path, data in bundle.items() if before[path] != data}
    if not changes:
        return "already installed: " + manifest["revision"]
    if not apply:
        return "dry-run: " + manifest["revision"] + "\n" + "\n".join(f"would write {p}" for p in changes)
    # Cooperating installers serialize; unrelated edits must be paused during apply.
    lock = target / ".project-information-install.lock"
    try:
        descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as exc:
        raise InstallError(f"install lock exists: {lock}; inspect interrupted installer before removing") from exc
    try:
        os.close(descriptor)
        if snapshot(target, (*FILES, RECEIPT)) != before:
            raise InstallError("target changed since preview; re-read and reconcile")
        apply_bundle(target, changes, before)
    finally:
        lock.unlink()
    return "installed: " + manifest["revision"] + "\n" + "\n".join(f"wrote {p}" for p in changes)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    release = commands.add_parser("manifest", help="print hashes from an explicit Git commit; does not certify release")
    release.add_argument("--source-dir", required=True)
    release.add_argument("--revision", required=True)
    update = commands.add_parser("install", help="preview/install a reviewed manifest; offline and dry-run by default")
    update.add_argument("--source-dir", required=True)
    update.add_argument("--target", required=True)
    update.add_argument("--manifest", required=True)
    update.add_argument("--apply", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "manifest":
            print(encoded(make_manifest(worktree(args.source_dir), args.revision)).decode(), end="")
        else:
            print(install(args.source_dir, args.target, load_manifest(Path(args.manifest)), args.apply))
    except (InstallError, OSError) as exc:
        print(f"project-information install: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
