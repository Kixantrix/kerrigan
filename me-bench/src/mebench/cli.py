"""``me-bench`` command line."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import json

from mebench import __version__, config

NOT_IMPLEMENTED = 2
STUBS = {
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


def _executor(args: argparse.Namespace):
    from mebench import executors
    if args.executor == "host-unsafe":
        print("warning: --executor host-unsafe runs repository code on this machine without a sandbox; "
              "use it only for trusted fixtures", file=sys.stderr)
    return executors.make(args.executor, harbor=args.harbor, jobs_dir=Path(args.jobs_dir))


def _mine(args: argparse.Namespace) -> int:
    from mebench import envbuild, mine
    install_config = json.loads(Path(args.install_config).read_text()) if args.install_config else None
    builder = envbuild.make(args.builder, image=args.image, setup=args.setup, install_config=install_config)
    prs = {}
    if args.prs:
        prs = {int(p["number"]): p for p in json.loads(Path(args.prs).read_text())}
    repo = Path(args.repo).resolve()
    cfg = mine.MineConfig(repo=repo, out=Path(args.out), repo_name=args.repo_name or f"local/{repo.name}",
                          rev=args.rev, since=args.since, max_tasks=args.max, builder=builder,
                          test_cmd=args.test_cmd, held_out=args.held_out, flake_repeats=args.flake_repeats,
                          require_pr=not args.all_commits, prs=prs)
    report = mine.mine(cfg, _executor(args))
    for r in report["emitted"]:
        print(f"emitted  {r['task']}  ({r['work_type']}, {r['split']})")
    for r in report["rejected"]:
        print(f"rejected {r['reference'][:12]} pr={r['pr']}  {r['reason']}  {r.get('detail', '')}".rstrip())
    for r in report["errors"]:
        print(f"error    {r['reference'][:12]} pr={r['pr']}  {r['error']}", file=sys.stderr)
    print(f"{len(report['emitted'])} emitted, {len(report['rejected'])} rejected, {len(report['errors'])} errors; "
          f"report: {Path(args.out) / 'mining-report.json'}")
    return 1 if report["errors"] and not report["emitted"] else 0


def _admit(args: argparse.Namespace) -> int:
    from mebench import admit, harbor_checks, models, receipts
    profile = config.load(args.setups) if args.setups else {"setups": [], "endpoints": []}
    adm = profile.get("admission", {})
    setups = {s["id"]: s for s in profile["setups"]}
    auditors = [] if args.no_models else [
        admit.Auditor(sid, setups[sid]["family"], models.client_for(setups[sid], profile))
        for sid in adm.get("auditors", [])]
    jobs = Path(args.jobs_dir)
    hc = adm.get("harbor_check", {})
    check = None
    if hc.get("enabled") and not args.no_models:
        check = lambda d: harbor_checks.run_check(args.harbor, d, jobs, agent=hc.get("agent"),  # noqa: E731
                                                  model=hc.get("model"), rubric=hc.get("rubric"))
    lint = None
    if adm.get("harbor_lint", True) and not args.no_lint:
        lint = lambda d: harbor_checks.run_lint(args.harbor, d)  # noqa: E731
    cfg = admit.AdmitConfig(executor=_executor(args), auditors=auditors,
                            min_families=adm.get("min_families", 2), flake_repeats=adm.get("flake_repeats", 2),
                            check=check, check_family=hc.get("family", "anthropic"), check_model=hc.get("model"),
                            lint=lint, require_blind=adm.get("require_blind", False), force=args.force,
                            config_sha256=receipts.canonical_sha({"admission": adm, "no_models": args.no_models}))
    tasks = admit.task_dirs(args.tasks)
    if not tasks:
        print("no task directories found", file=sys.stderr)
        return 1
    states = []
    for task in tasks:
        receipt = admit.admit_task(task, cfg)
        state = receipt["decision"]["state"]
        states.append(state)
        print(f"{state:<23} {receipt['task']}  {', '.join(receipt['decision'].get('reasons', []))}".rstrip())
    return 1 if "error" in states else 0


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

    def executor_args(cmd: argparse.ArgumentParser) -> None:
        cmd.add_argument("--executor", choices=["harbor", "host-unsafe"], default="harbor",
                         help="harbor (sandboxed, needs Docker) or host-unsafe (trusted fixtures only)")
        cmd.add_argument("--harbor", default="harbor", help="harbor executable")
        cmd.add_argument("--jobs-dir", default=".mebench/jobs")

    mine_cmd = sub.add_parser("mine", help="Mine Harbor-format tasks from a repo's merged PRs.")
    mine_cmd.add_argument("repo")
    mine_cmd.add_argument("--out", default="tasks")
    mine_cmd.add_argument("--repo-name", help="owner/name used in task names and provenance")
    mine_cmd.add_argument("--rev", default="HEAD")
    mine_cmd.add_argument("--since")
    mine_cmd.add_argument("--max", type=int, default=20)
    mine_cmd.add_argument("--builder", choices=["python", "image", "dockerfile", "swe-rebench"], default="python")
    mine_cmd.add_argument("--image", help="base image (image builder) or registry (swe-rebench builder)")
    mine_cmd.add_argument("--setup", action="append", help="extra RUN step (repeatable)")
    mine_cmd.add_argument("--install-config", help="SWE-rebench-V2 install_config JSON file")
    mine_cmd.add_argument("--test-cmd", help="test command; {tests} expands to the hidden test files")
    mine_cmd.add_argument("--held-out", type=float, default=0.2, help="fraction of tasks labelled held-out")
    mine_cmd.add_argument("--flake-repeats", type=int, default=2)
    mine_cmd.add_argument("--prs", help="JSON from `gh pr list --state merged --json number,title,body`")
    mine_cmd.add_argument("--all-commits", action="store_true", help="also mine commits without a PR number")
    executor_args(mine_cmd)
    mine_cmd.set_defaults(func=_mine)

    admit_cmd = sub.add_parser("admit", help="Admission review of task directories or task stores.")
    admit_cmd.add_argument("tasks", nargs="+")
    admit_cmd.add_argument("--setups", help="profile with the admission section (auditors, harbor_check)")
    admit_cmd.add_argument("--no-models", action="store_true", help="skip model audits and harbor check")
    admit_cmd.add_argument("--no-lint", action="store_true")
    admit_cmd.add_argument("--force", action="store_true", help="ignore cached receipts")
    executor_args(admit_cmd)
    admit_cmd.set_defaults(func=_admit)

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
