"""``me-bench`` command line. Only ``init`` and ``validate`` do real work so far."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from mebench import __version__, config

NOT_IMPLEMENTED = 2
STUBS = {
    "mine": ("Mine tasks from a repo's merged PRs into Harbor task format.", "ME-003"),
    "admit": ("Admission review: mechanical check plus multi-model audit.", "ME-004"),
    "run": ("Run admitted tasks across setups and grade them.", "ME-005"),
    "report": ("Scorecard, ROI view and delegation matrix.", "ME-007/ME-011"),
}


def _init(args: argparse.Namespace) -> int:
    target = Path(args.path)
    if target.exists() and not args.force:
        print(f"{target} already exists (use --force to overwrite)", file=sys.stderr)
        return 1
    text = config.example_text()
    target.write_text(text, encoding="utf-8")
    config.load(target)
    print(f"wrote {target}; edit endpoints, harnesses, hardware and setups, then run 'me-bench validate {target}'")
    return 0


def _validate(args: argparse.Namespace) -> int:
    try:
        data = config.load(args.path)
    except config.ConfigError as exc:
        print(exc, file=sys.stderr)
        return 1
    enabled = [s["id"] for s in data["setups"] if s.get("enabled", True)]
    print(f"ok: profile '{data['profile']['name']}', {len(enabled)} enabled setup(s): {', '.join(enabled)}")
    return 0


def _stub(task: str):
    def run(args: argparse.Namespace) -> int:
        print(f"me-bench {args.command}: not implemented yet ({task})", file=sys.stderr)
        return NOT_IMPLEMENTED
    return run


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="me-bench", description=__doc__)
    p.add_argument("--version", action="version", version=f"me-bench {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    init = sub.add_parser("init", help="Write an editable setups.yaml (environment detection comes later).")
    init.add_argument("path", nargs="?", default="setups.yaml")
    init.add_argument("--force", action="store_true")
    init.set_defaults(func=_init)

    validate = sub.add_parser("validate", help="Validate a setups.yaml profile.")
    validate.add_argument("path", nargs="?", default="setups.yaml")
    validate.set_defaults(func=_validate)

    for name, (help_text, task) in STUBS.items():
        stub = sub.add_parser(name, help=f"{help_text} (not implemented: {task})")
        stub.set_defaults(func=_stub(task))
    return p


def main(argv: list[str] | None = None) -> int:
    p = parser()
    args, extra = p.parse_known_args(argv)
    if extra and args.command not in STUBS:
        p.error(f"unrecognized arguments: {' '.join(extra)}")
    return args.func(args)
