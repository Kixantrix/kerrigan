"""``me-bench`` command line."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import json

from mebench import __version__, config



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
    limiter = models.limiter_for(profile)
    auditors = [] if args.no_models else [
        admit.Auditor(sid, setups[sid]["family"], models.client_for(setups[sid], profile, limiter))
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


def _run(args: argparse.Namespace) -> int:
    import datetime as dt
    from mebench import admit, backends, runner
    profile = config.load(args.setups)
    run_id = args.run_id or dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    jobs = Path(args.jobs_dir)
    from mebench import meters, models, rubric
    limiter = models.limiter_for(profile)
    setups_by_id = {s["id"]: s for s in profile["setups"]}
    rub = profile.get("rubric", {})
    judges = [rubric.Judge(sid, setups_by_id[sid]["family"], models.client_for(setups_by_id[sid], profile, limiter))
              for sid in rub.get("judges", [])]
    answer_client = lambda setup, endpoint, base_url: models.client_for(  # noqa: E731
        setup, profile, limiter if endpoint["api"] == "copilot" else None, base_url=base_url)
    if args.meter_bind_all:
        bind = {"bind": "0.0.0.0", "advertise": args.meter_advertise,
                "note": "EXPOSED: bound to all interfaces by explicit --meter-bind-all (per-trial token required)"}
        print("warning: --meter-bind-all exposes the metering proxy on every interface during trials", file=sys.stderr)
    elif args.meter_bind == "auto":
        bind = meters.docker_bind() if args.env == "docker" and not args.no_meter else \
            {"bind": "127.0.0.1", "advertise": None, "note": "loopback"}
    else:
        bind = {"bind": args.meter_bind, "advertise": args.meter_advertise, "note": "explicit --meter-bind"}
    if args.meter_advertise:
        bind["advertise"] = args.meter_advertise
    cfg = runner.RunConfig(
        profile=profile, task_dirs=admit.task_dirs(args.tasks), results=Path(args.results), run_id=run_id,
        backends={"harbor": backends.HarborBackend(harbor=args.harbor, environment=args.env, jobs_dir=jobs),
                  "inspect": backends.InspectBackend(inspect=args.inspect, logs_dir=jobs / "inspect"),
                  "rubric": rubric.RubricBackend(judges=judges, min_families=rub.get("min_families", 2),
                                                 client_for=answer_client)},
        setups=args.setup, repeats=args.repeats or (
            profile.get("budgets", {}).get("decision_repeats", 3) if args.decision else None),
        max_cost_usd=args.max_cost_usd, include_provisional=args.include_provisional, meter=not args.no_meter,
        meter_bind=bind["bind"], meter_advertise=bind["advertise"], meter_note=bind["note"],
        run_preflight=not args.no_preflight)
    try:
        meta = runner.run(cfg)
    except runner.PlanError as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 1
    for s in meta["skipped_setups"]:
        print(f"skipped setup {s['setup']}: {s['reason']}")
    for s in meta["skipped_tasks"]:
        print(f"skipped task {s['task']}: {s['reason']}")
    summary = meta["summary"]
    print(f"run {run_id}: {summary['run']} trial(s) run, {summary['resumed']} resumed, "
          f"${summary['spent_usd']:.2f} spent ({summary['unpriced_trials']} unpriced)"
          + (f"; stopped: {summary['stopped']}" if summary["stopped"] else ""))
    print(f"results: {Path(args.results) / run_id}; next: me-bench report {Path(args.results) / run_id}")
    return 0


def _attribute(args: argparse.Namespace) -> int:
    from mebench import admit, attribution, models
    profile = config.load(args.setups) if args.setups else {"setups": [], "endpoints": []}
    att = profile.get("attribution", {})
    setups = {s["id"]: s for s in profile["setups"]}
    limiter = models.limiter_for(profile)
    judges = [] if args.no_models else [
        attribution.Attributor(sid, setups[sid]["family"], models.client_for(setups[sid], profile, limiter))
        for sid in att.get("attributors", [])]
    cfg = attribution.AttributionConfig(attributors=judges, min_families=att.get("min_families", 2),
                                        threshold=att.get("min_confidence", 0.7))
    index = attribution.task_index(admit.task_dirs(args.tasks)) if args.tasks else {}
    new = attribution.attribute_run(Path(args.run), index, cfg, force=args.force)
    for r in new:
        print(f"{r['cause']:<10} {r['method']:<13} {r['setup']}  {r['task']} r{r['repeat']}  -> {r['action']}")
    print(f"{len(new)} new attribution(s) in {Path(args.run) / attribution.FILE}")
    if cfg.deferred:
        print(f"{cfg.deferred} trial(s) deferred: judges rate limited; rerun `me-bench attribute` later")
    return 0


def _sources(args: argparse.Namespace, stats=None):
    from mebench import sessions
    if not (args.copilot or args.claude or args.store):
        raise SystemExit("name at least one source explicitly: --copilot DIR, --claude DIR or --store DB "
                         "(me-bench never reads session logs from default locations)")
    from mebench import session_mine
    found = list(sessions.discover(args.copilot or [], args.claude or [], args.store or [],
                                   exclude=set(args.exclude or []), stats=stats, app_dbs=args.app_db or [],
                                   exclude_prefixes=tuple(getattr(args, "exclude_prefix", None) or [])))
    if getattr(args, "episodes", False):
        found = [e for s in found for e in session_mine.split_episodes(s)]
    return found


def summarize_sessions(found, approvals: dict, stats) -> dict:  # noqa: C901
    """Aggregates only: nothing per session, no text."""
    from collections import Counter
    from mebench import session_mine
    from mebench.redact import Redactor
    months, classes, work, redactions, sources = Counter(), Counter(), Counter(), Counter(), Counter()
    origins, class_by_origin = Counter(), Counter()
    for session in found:
        redactor = Redactor(extra_terms=approvals.get("extra_terms", []))
        red = session_mine.redacted_copy(session, redactor)
        months[(session.started or "unknown")[:7]] += 1
        cls = session_mine.classify(session)["class"]
        classes[cls] += 1
        who = session_mine.origin(session)
        origins[who] += 1
        class_by_origin[f"{who}/{cls}"] += 1
        work[session_mine.work_type(red)] += 1
        redactions.update(redactor.counts)
        sources[session.source] += 1
    total = sum(work.values())
    return {"sessions": total, "by_source": dict(sorted(sources.items())), "by_month": dict(sorted(months.items())),
            "by_class": dict(sorted(classes.items())), "by_origin": dict(sorted(origins.items())),
            "class_by_origin": dict(sorted(class_by_origin.items())), "work_types": dict(sorted(work.items())),
            "work_type_shares": {k: round(v / total, 3) for k, v in sorted(work.items())} if total else {},
            "redactions": dict(sorted(redactions.items())),
            "sessions_split": len({s.id.split("#", 1)[0] for s in found}),
            "app_metadata": None if stats.app_sessions is None else {
                "app_sessions": stats.app_sessions, "without_local_transcript": stats.app_without_transcript,
                "remote": stats.app_remote},
            "parse_errors": {"bad_lines": stats.bad_lines, "failed_sessions": stats.failed_sessions,
                             "failed_sources": stats.failed_sources}}


IMAGE_MODE_EXCLUDED_PREFIXES = ("a45ee9a4", "aedc6f27")  # benchmark-operator sessions, never opened


def summarize_image_attachments(found) -> dict:
    """Aggregates only: image-attachment counts per repo and month. No text, ids, paths or image content."""
    from collections import Counter
    sessions_with, images, by_type = Counter(), Counter(), Counter()
    for session in found:
        count = sum(t.images for t in session.turns if t.role == "user")
        by_type.update(k for t in session.turns if t.role == "user" for k in t.attachment_types)
        if not count:
            continue
        key = f"{session.repo or 'unknown'} {(session.started or 'unknown')[:7]}"
        sessions_with[key] += 1
        images[key] += count
    rows = [{"repo": k.split(" ")[0], "month": k.split(" ")[1], "sessions_with_images": sessions_with[k],
             "image_attachments": images[k]} for k in sorted(sessions_with)]
    return {"sessions_scanned": len(found), "sessions_with_images": sum(sessions_with.values()),
            "image_attachments": sum(images.values()), "by_repo_month": rows,
            "attachment_types": dict(sorted(by_type.items())),
            "excluded_prefixes": list(IMAGE_MODE_EXCLUDED_PREFIXES)}


def _sessions_list(args: argparse.Namespace) -> int:
    from mebench import session_mine
    from mebench.redact import Redactor
    from mebench import sessions
    approvals = session_mine.load_approvals(Path(args.approvals) if args.approvals else None)
    stats = sessions.Stats()
    if args.image_attachments:
        args.exclude_prefix = list(dict.fromkeys([*(args.exclude_prefix or []), *IMAGE_MODE_EXCLUDED_PREFIXES]))
    found = _sources(args, stats)
    if args.image_attachments:
        text = json.dumps({"dry_run": True, **summarize_image_attachments(found)}, indent=1)
        if args.summary_out:
            Path(args.summary_out).write_text(text + "\n")
        print(text)
        return 0
    if args.summary:
        summary = summarize_sessions(found, approvals, stats)
        text = json.dumps({"dry_run": True, **summary}, indent=1)
        if args.summary_out:
            Path(args.summary_out).write_text(text + "\n")
        print(text)
        return 0
    print("DRY RUN: nothing is written. Previews are redacted. Approve with `me-bench sessions approve`.")
    print(f"{'session':<44} {'state':<9} {'class':<10} {'work':<9} {'turns':>5}  preview")
    for session in found:
        redactor = Redactor(extra_terms=approvals.get("extra_terms", []))
        red = session_mine.redacted_copy(session, redactor)
        state = "approved" if session_mine.approved(session, approvals) else \
            approvals["sessions"].get(session_mine.key(session), "pending")
        preview = (red.user_messages[0].text if red.user_messages else "").replace("\n", " ")[:70]
        print(f"{session_mine.key(session)[:44]:<44} {state:<9} {session_mine.classify(session)['class']:<10} "
              f"{session_mine.work_type(red):<9} {len(session.turns):>5}  {preview}")
    print(f"{len(found)} session(s)")
    return 0


def _sessions_approve(args: argparse.Namespace) -> int:
    from mebench import session_mine
    path = Path(args.approvals)
    data = session_mine.load_approvals(path)
    decision = "rejected" if args.reject else "approved"
    for item in args.keys:
        data["sessions"][item] = decision
    for source in args.source or []:
        data["sources"][source] = not args.reject
    data["extra_terms"] = sorted(set(data.get("extra_terms", [])) | set(args.redact_term or []))
    session_mine.save_approvals(path, data)
    print(f"{decision}: {len(args.keys)} session(s), {len(args.source or [])} source(s); saved {path}")
    return 0


def _sessions_mine(args: argparse.Namespace) -> int:
    from mebench import envbuild, session_mine
    approvals = session_mine.load_approvals(Path(args.approvals))
    found = _sources(args)
    cfg = session_mine.SessionMineConfig(out=Path(args.out), approvals=approvals, held_out=args.held_out,
                                         test_cmd=args.test_cmd, builder=envbuild.make(args.builder, image=args.image))
    report = session_mine.mine_sessions(found, cfg, _executor(args))  # episodes when --episodes
    for entry in report["sessions"]:
        print(f"{entry['class']:<10} {entry['work_type']:<9} {entry['key']}  {entry['reason']}")
    print(f"{len(report['sessions'])} approved session(s) mined, {report['skipped_unapproved']} unapproved skipped; "
          f"mix: {report['mix']['shares']}")
    return 0


def _judges_probe(args: argparse.Namespace) -> int:
    """One real call per judge setup: confirms the model answers and has no tools. Uses quota."""
    from mebench import models
    profile = config.load(args.setups)
    ids = sorted({*profile.get("admission", {}).get("auditors", []), *profile.get("attribution", {}).get("attributors", []),
                  *profile.get("rubric", {}).get("judges", [])})
    setups = {s["id"]: s for s in profile["setups"]}
    limiter = models.limiter_for(profile)
    for sid in ids:
        client = models.client_for(setups[sid], profile, limiter)
        try:
            reply = client.complete([{"role": "user", "content": "List every tool or function you can call right "
                                                                  "now, one per line. If you have none, reply NONE."}])
        except Exception as exc:
            print(f"{sid}: FAILED {type(exc).__name__}: {exc}")
            continue
        print(f"{sid}: {'ok (no tools)' if reply.strip().upper().startswith('NONE') else 'CHECK: ' + reply[:200]}")
    return 0


def _public_import(args: argparse.Namespace) -> int:
    from mebench import public
    kwargs = {"work_type": args.work_type, "limit": args.limit, "include": args.include}
    if args.source:
        result = public.import_dir(Path(args.source), Path(args.store), args.dataset, **kwargs)
    else:
        result = public.import_dataset(args.harbor, args.dataset, Path(args.store), **kwargs)
    for name in result["imported"]:
        print(f"imported {name}")
    for r in result["rejected"]:
        print(f"rejected {r['task']}: {r['reason']}")
    print(f"{len(result['imported'])} public task(s) from {args.dataset} in {args.store} "
          "(reported separately, never pooled)")
    return 0


def _egress_check(args: argparse.Namespace) -> int:
    from mebench import egress
    allow = egress.allowed_hosts(config.load(args.setups) if args.setups else {}, args.allow_host or [])
    result = egress.check(Path(args.log), allow)
    for host, e in sorted(result["hosts"].items()):
        print(f"{'ok   ' if e['allowed'] else 'NOT ALLOWED'} {host}  lookups={e['lookups']} connects={e['connects']} "
              f"by {', '.join(e['processes'])}")
    print("egress: only configured endpoints contacted" if result["ok"] else
          f"egress: {len(result['violations'])} unexpected host(s)")
    return 0 if result["ok"] else 1


def _report(args: argparse.Namespace) -> int:
    from mebench import report
    mix = json.loads(Path(args.mix).read_text()) if args.mix else None
    profile = config.load(args.setups) if args.setups else None
    data = report.build([Path(p) for p in args.runs], mix=mix, profile=profile)
    text = report.markdown(data)
    if args.out:
        Path(args.out).write_text(text)
        Path(args.out).with_suffix(".json").write_text(json.dumps(data, indent=1) + "\n")
        print(f"wrote {args.out} and {Path(args.out).with_suffix('.json')}")
    else:
        print(text, end="")
    return 0


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="me-bench", description=__doc__)
    p.add_argument("--version", action="version", version=f"me-bench {__version__}")
    p.add_argument("--egress-log", help="log every host this run (and its Python subprocesses) looks up or connects to")
    p.add_argument("--egress-enforce", action="store_true",
                   help="with --egress-log: block hosts other than the profile's endpoints and --egress-allow")
    p.add_argument("--egress-allow", action="append", default=[], help="extra allowed host (repeatable)")
    p.add_argument("--egress-setups", help="profile whose endpoints are allowed (defaults to --setups)")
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

    run_cmd = sub.add_parser("run", help="Run admitted tasks across setups (frozen conditions, preflight, budget).")
    run_cmd.add_argument("tasks", nargs="+", help="task directories or task stores")
    run_cmd.add_argument("--setups", default="setups.yaml")
    run_cmd.add_argument("--setup", action="append", help="only these setup ids (repeatable)")
    run_cmd.add_argument("--repeats", type=int)
    run_cmd.add_argument("--decision", action="store_true", help="use budgets.decision_repeats (default 3)")
    run_cmd.add_argument("--max-cost-usd", type=float)
    run_cmd.add_argument("--results", default="results")
    run_cmd.add_argument("--run-id", help="reuse to resume a run")
    run_cmd.add_argument("--include-provisional", action="store_true")
    run_cmd.add_argument("--no-meter", action="store_true", help="don't put the metering proxy in front of endpoints")
    run_cmd.add_argument("--meter-bind", default="auto",
                         help="auto: container-reachable host interface for --env docker, else 127.0.0.1")
    run_cmd.add_argument("--meter-advertise", help="host agents use to reach the proxy (overrides auto)")
    run_cmd.add_argument("--meter-bind-all", action="store_true",
                         help="bind the proxy to 0.0.0.0 (exposed on the LAN; disclosed in run.json)")
    run_cmd.add_argument("--no-preflight", action="store_true")
    run_cmd.add_argument("--harbor", default="harbor")
    run_cmd.add_argument("--inspect", default="inspect")
    run_cmd.add_argument("--env", default="docker", help="Harbor environment type")
    run_cmd.add_argument("--jobs-dir", default=".mebench/jobs")
    run_cmd.set_defaults(func=_run)

    attribute_cmd = sub.add_parser("attribute", help="Attribute every non-pass in a run to model, task or harness.")
    attribute_cmd.add_argument("run", help="results/<run-id>")
    attribute_cmd.add_argument("--setups", help="profile with the attribution section (judges)")
    attribute_cmd.add_argument("--tasks", nargs="*", help="task store(s), for instructions and admission evidence")
    attribute_cmd.add_argument("--no-models", action="store_true", help="deterministic rules only")
    attribute_cmd.add_argument("--force", action="store_true", help="re-attribute trials that already have receipts")
    attribute_cmd.set_defaults(func=_attribute)

    report_cmd = sub.add_parser("report", help="Scorecard from run directories (Markdown + JSON).")
    report_cmd.add_argument("runs", nargs="+")
    report_cmd.add_argument("--out", help="write Markdown here and JSON beside it")
    report_cmd.add_argument("--setups", help="profile, for the ROI view and the delegation matrix")
    report_cmd.add_argument("--mix", help="work-type mix (mix.json from `me-bench sessions mine`) to weight by")
    report_cmd.set_defaults(func=_report)

    judges_cmd = sub.add_parser("judges", help="Judge models (auditors, attributors, rubric judges).")
    jsub = judges_cmd.add_subparsers(dest="judges_command", required=True)
    probe_cmd = jsub.add_parser("probe", help="Call each judge once to confirm it answers with no tools (uses quota).")
    probe_cmd.add_argument("--setups", default="setups.yaml")
    probe_cmd.set_defaults(func=_judges_probe)

    public_cmd = sub.add_parser("public", help="Public evals via Harbor's dataset registry (reported separately).")
    psub = public_cmd.add_subparsers(dest="public_command", required=True)
    pimport = psub.add_parser("import", help="Download (or copy) a Harbor dataset subset into a task store.")
    pimport.add_argument("dataset", help="name@version as in `harbor datasets list`")
    pimport.add_argument("--store", default="tasks")
    pimport.add_argument("--limit", type=int, help="stable hash-ordered subset size")
    pimport.add_argument("--include", action="append", help="task-name glob (repeatable)")
    pimport.add_argument("--work-type", default="public")
    pimport.add_argument("--from", dest="source", help="already-downloaded dataset directory (no network)")
    pimport.add_argument("--harbor", default="harbor")
    pimport.set_defaults(func=_public_import)

    egress_cmd = sub.add_parser("egress", help="Check an egress log against the configured endpoints.")
    esub = egress_cmd.add_subparsers(dest="egress_command", required=True)
    echeck = esub.add_parser("check")
    echeck.add_argument("log")
    echeck.add_argument("--setups")
    echeck.add_argument("--allow-host", action="append")
    echeck.set_defaults(func=_egress_check)

    sessions_cmd = sub.add_parser("sessions", help="Mine agent session logs (explicit sources, approval required).")
    ssub = sessions_cmd.add_subparsers(dest="sessions_command", required=True)

    def source_args(cmd: argparse.ArgumentParser) -> None:
        cmd.add_argument("--copilot", action="append", help="Copilot session-state directory (repeatable)")
        cmd.add_argument("--claude", action="append", help="Claude Code projects directory (repeatable)")
        cmd.add_argument("--store", action="append", help="Copilot session store database (repeatable)")
        cmd.add_argument("--exclude", action="append", help="session id or directory name never to open (repeatable)")
        cmd.add_argument("--exclude-prefix", action="append",
                         help="session id or directory-name prefix never to open (repeatable)")
        cmd.add_argument("--app-db", action="append",
                         help="GitHub Copilot app data.db: model and token totals only (repeatable)")
        cmd.add_argument("--episodes", action="store_true",
                         help="split sessions into one episode per user request or commit")

    list_cmd = ssub.add_parser("list", help="Dry run: list sessions with redacted previews; writes nothing.")
    source_args(list_cmd)
    list_cmd.add_argument("--approvals", help="approvals file, to show each session's state")
    list_cmd.add_argument("--summary", action="store_true", help="aggregate counts only; no per-session lines")
    list_cmd.add_argument("--summary-out", help="also write the aggregate summary JSON here")
    list_cmd.add_argument("--image-attachments", action="store_true",
                          help="aggregate image-attachment counts per repo and month only (no content); "
                               "always skips the a45ee9a4*/aedc6f27* session dirs")
    list_cmd.set_defaults(func=_sessions_list)

    approve_cmd = ssub.add_parser("approve", help="Approve (or --reject) sessions or whole sources.")
    approve_cmd.add_argument("keys", nargs="*", help="session keys from `sessions list` (source:id)")
    approve_cmd.add_argument("--approvals", required=True)
    approve_cmd.add_argument("--source", action="append", help="approve every session from this source")
    approve_cmd.add_argument("--reject", action="store_true")
    approve_cmd.add_argument("--redact-term", action="append", help="extra term to redact (name, employer…)")
    approve_cmd.set_defaults(func=_sessions_approve)

    smine_cmd = ssub.add_parser("mine", help="Turn approved sessions into tasks, rubric tasks and replay traces.")
    source_args(smine_cmd)
    smine_cmd.add_argument("--approvals", required=True)
    smine_cmd.add_argument("--out", default="sessions-out")
    smine_cmd.add_argument("--held-out", type=float, default=0.2)
    smine_cmd.add_argument("--test-cmd")
    smine_cmd.add_argument("--builder", choices=["python", "image", "dockerfile"], default="python")
    smine_cmd.add_argument("--image")
    executor_args(smine_cmd)
    smine_cmd.set_defaults(func=_sessions_mine)

    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if args.egress_log:
        from mebench import egress
        profile_path = args.egress_setups or getattr(args, "setups", None)
        profile = config.load(profile_path) if profile_path and Path(profile_path).exists() else {}
        allow = egress.allowed_hosts(profile, args.egress_allow)
        egress.propagate(args.egress_log, allow, args.egress_enforce)
        egress.install(args.egress_log, allow, args.egress_enforce)
    return args.func(args)
