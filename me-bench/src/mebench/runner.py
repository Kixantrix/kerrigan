"""``me-bench run``: admitted tasks x enabled setups x repeats, with frozen conditions, preflight and budgets.

Results go to ``<results>/<run_id>/``: ``run.json`` (plan, conditions, preflight, budget, summary) and
``trials.jsonl`` (append-only, one record per attempt). Re-running the same run id resumes: finished trials
are skipped. A trial that errors (harness or infrastructure fault) is retried once and both attempts are kept.
Trials run one at a time; ``concurrency`` is recorded in the condition but sweeps come later.
"""

from __future__ import annotations

import datetime as dt
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from mebench import budget as budgets
from mebench import attribution, conditions, energy, harbor_task, meters, models, preflight, receipts, tasks


class PlanError(RuntimeError):
    pass


@dataclass
class RunConfig:
    profile: dict
    task_dirs: list[Path]
    results: Path
    run_id: str
    backends: dict[str, Any]
    setups: list[str] | None = None
    repeats: int | None = None
    max_cost_usd: float | None = None
    include_provisional: bool = False
    meter: bool = True
    meter_bind: str = "127.0.0.1"
    meter_advertise: str | None = None  # host the agent uses to reach the proxy, e.g. host.docker.internal
    meter_note: str = "loopback"
    retry_errors: int = 1
    run_preflight: bool = True
    ps_runner: Callable = preflight.local_runner
    energy_factory: Callable | None = energy.sampler_for  # hardware -> sampler | None
    probe: Callable = preflight.health
    tools: dict = field(default_factory=dict)


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def load_tasks(task_dirs: list[Path], include_provisional: bool) -> tuple[list[dict], list[dict]]:
    """(runnable task entries, skipped with reasons). Harbor tasks need an admission receipt."""
    ok_states = receipts.ADMITTED + (("provisional",) if include_provisional else ())
    runnable, skipped = [], []
    for task_dir in task_dirs:
        meta = tasks.load_task(task_dir)
        toml = harbor_task.read_toml(task_dir)
        entry = {"dir": task_dir, "name": toml.get("task", {}).get("name", task_dir.name), "meta": meta,
                 "kind": meta.get("kind", "harbor"), "sha256": harbor_task.content_hash(task_dir)}
        if entry["meta"].get("source") == "public-eval" and receipts.current(task_dir) is None:
            entry["admission"] = "public eval (reviewed upstream; not re-admitted)"
            runnable.append(entry)
            continue
        if entry["kind"] == "rubric":
            entry["admission"] = "judge-graded rubric (not admission-reviewed)"
            runnable.append(entry)
            continue
        if entry["kind"] == "inspect":
            entry["inspect_task"] = task_dir / meta["inspect_task"]
            entry["admission"] = "not reviewed (inspect task)"
            runnable.append(entry)
            continue
        receipt = receipts.current(task_dir)
        state = receipt["decision"]["state"] if receipt else "no receipt"
        if state not in ok_states:
            skipped.append({"task": entry["name"], "reason": f"admission: {state}"})
            continue
        entry["admission"] = state
        runnable.append(entry)
    return runnable, skipped


def plan(cfg: RunConfig, runnable: list[dict]) -> tuple[list[dict], list[dict]]:
    """[{setup, parts, tasks}] to run, plus setups skipped with reasons."""
    profile = cfg.profile
    chosen = [s for s in profile["setups"] if s.get("enabled", True) and (not cfg.setups or s["id"] in cfg.setups)]
    if cfg.setups:
        missing = set(cfg.setups) - {s["id"] for s in profile["setups"]}
        if missing:
            raise PlanError(f"unknown setups: {', '.join(sorted(missing))}")
    groups, skipped = [], []
    for setup in chosen:
        parts = conditions.resolve(profile, setup["id"])
        runner = parts["harness"]["runner"]
        kind = {"inspect": "inspect", "harbor": "harbor"}.get(runner)
        kinds = {kind} if kind else set()
        if "rubric" in cfg.backends:
            kinds.add("rubric")
        types = set(setup.get("work_types") or [])
        selected = [t for t in runnable if t["kind"] in kinds and (not types or t["meta"]["work_type"] in types)]
        if runner == "native" and any(t["kind"] == "harbor" for t in runnable):
            skipped.append({"setup": setup["id"], "reason": "native runner is a profile plug-in (ME-012); "
                            "only rubric tasks run for this setup"})
        if not selected:
            if runner != "native":
                skipped.append({"setup": setup["id"], "reason": f"no admitted {kind} tasks for this setup"})
            continue
        groups.append({"setup": setup, "parts": parts, "tasks": selected})
    return groups, skipped


def _advertise(url: str, host: str | None) -> str:
    return re.sub(r"^(https?://)[^/:]+", rf"\g<1>{host}", url) if host else url


def _merge_usage(trial: dict, meter: dict | None) -> dict:
    usage = dict(trial.get("usage") or {})
    for key in ("input_tokens", "output_tokens", "cached_input_tokens"):
        if usage.get(key) is None and meter and meter.get(key) is not None:
            usage[key] = meter[key]
            usage["source"] = "meter"
    return usage


def run(cfg: RunConfig) -> dict:
    profile = cfg.profile
    runnable, skipped_tasks = load_tasks(cfg.task_dirs, cfg.include_provisional)
    groups, skipped_setups = plan(cfg, runnable)
    repeats = cfg.repeats or profile.get("budgets", {}).get("screening_repeats", 1)
    cap = cfg.max_cost_usd if cfg.max_cost_usd is not None else profile.get("budgets", {}).get("max_cost_usd")
    per_trial = profile.get("budgets", {}).get("estimate_tokens_per_trial")

    checks = {}
    if cfg.run_preflight:
        for g in groups:
            endpoint = g["parts"]["endpoint"]
            if endpoint["id"] not in checks:
                checks[endpoint["id"]] = preflight.check_endpoint(endpoint, g["parts"]["hardware"],
                                                                  run=cfg.ps_runner, probe=cfg.probe)
        refused = [g for g in groups if checks[g["parts"]["endpoint"]["id"]]["refusals"]]
        for g in refused:
            skipped_setups.append({"setup": g["setup"]["id"], "reason": "preflight refused: "
                                   + "; ".join(checks[g["parts"]["endpoint"]["id"]]["refusals"])})
        groups = [g for g in groups if g not in refused]

    run_dir = Path(cfg.results) / cfg.run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    trials_path = run_dir / "trials.jsonl"
    done = {}
    if trials_path.exists():
        for line in trials_path.read_text().splitlines():
            rec = json.loads(line)
            done.setdefault((rec["condition_sha256"], rec["unit"], rec["unit_repeat"]), []).append(rec)

    attributed = attribution.load(run_dir)
    frozen = {}
    for g in groups:
        task_map = {t["name"]: t["sha256"] for t in g["tasks"]}
        frozen[g["setup"]["id"]] = conditions.freeze(profile, g["setup"]["id"], tasks=task_map, tools=cfg.tools)

    spend = budgets.Budget(cap)
    for recs in done.values():
        for rec in recs:
            spend.charge(rec.get("cost_usd"))
    estimates = {}
    for g in groups:
        sha = frozen[g["setup"]["id"]]["condition_sha256"]
        units = len(g["tasks"]) * repeats if g["parts"]["harness"]["runner"] != "inspect" else len(g["tasks"])
        remaining = units - sum(1 for t in g["tasks"] for r in range(0, repeats + 1) if (sha, t["name"], r) in done)
        estimates[g["setup"]["id"]] = budgets.estimate(g["setup"].get("price"), max(0, remaining), per_trial)
    known = sum(v for v in estimates.values() if v is not None)
    if cap is not None and spend.spent + known > cap:
        raise PlanError(f"estimated cost ${known:.2f} (plus ${spend.spent:.2f} already spent) exceeds "
                        f"max_cost_usd ${cap:.2f}; reduce setups, tasks or repeats, or raise the cap")
    meta = {"run_id": cfg.run_id, "created_at": now(), "profile": profile["profile"]["name"], "repeats": repeats,
            "max_cost_usd": cap, "estimated_cost_usd": estimates, "conditions": frozen, "preflight": checks,
            "meter": ({"bind": cfg.meter_bind, "advertise": cfg.meter_advertise, "per_trial_token": True,
                       "note": cfg.meter_note} if cfg.meter else {"disabled": True}),
            "skipped_tasks": skipped_tasks, "skipped_setups": skipped_setups,
            "tasks": {t["name"]: {"sha256": t["sha256"], "admission": t["admission"], "split": t["meta"]["split"],
                                  "work_type": t["meta"]["work_type"], "source": t["meta"].get("source")}
                      for t in runnable}}
    prior_meta = run_dir / "run.json"
    if prior_meta.exists():
        meta["created_at"] = json.loads(prior_meta.read_text()).get("created_at", meta["created_at"])
    prior_meta.write_text(json.dumps(meta, indent=1, sort_keys=True) + "\n")

    counts = {"run": 0, "resumed": 0, "not_run_budget": 0}
    stopped = None
    with trials_path.open("a") as out:
        def record(rec: dict) -> None:
            out.write(json.dumps(rec, sort_keys=True) + "\n")
            out.flush()

        for g in groups:
            setup, parts = g["setup"], g["parts"]
            cond = frozen[setup["id"]]
            endpoint, harness = parts["endpoint"], parts["harness"]
            units = [(t, r) for t in g["tasks"] for r in range(1, repeats + 1)] if harness["runner"] != "inspect" \
                else [(t, 0) for t in g["tasks"]]
            for task, repeat in units:
                key = (cond["condition_sha256"], task["name"], repeat)
                prior = done.get(key, [])
                last_attempt = max((r["attempt"] for r in prior), default=0)
                finished = prior and (any(r["outcome"] != "error" for r in prior if r["attempt"] == last_attempt)
                                      or last_attempt > cfg.retry_errors)
                rerun_reason = None
                if finished:
                    last = [r for r in prior if r["attempt"] == last_attempt]
                    causes = {(attributed.get(attribution.trial_key(r)) or {}).get("cause") for r in last}
                    already = any(r.get("rerun_reason") for r in prior)
                    if causes & {"harness", "unresolved"} and not already:
                        finished = False
                        rerun_reason = f"attribution: {sorted(causes & {'harness', 'unresolved'})[0]}"
                if finished:
                    counts["resumed"] += 1
                    continue
                if stopped and stopped.startswith("judges"):
                    counts["not_run_deferred"] = counts.get("not_run_deferred", 0) + 1
                    continue
                if spend.exhausted:
                    counts["not_run_budget"] += 1
                    stopped = stopped or f"max_cost_usd ${cap:.2f} reached (${spend.spent:.2f} spent)"
                    continue
                attempt = last_attempt
                while True:
                    attempt += 1
                    job = f"{cfg.run_id}__{setup['id']}__{task['dir'].name}__r{repeat}__a{attempt}"
                    base_url = endpoint.get("base_url")
                    started = now()
                    backend = cfg.backends["rubric" if task["kind"] == "rubric" else
                                           "inspect" if harness["runner"] == "inspect" else "harbor"]
                    hardware = parts["hardware"] if endpoint["kind"] == "local" else None
                    sampler = cfg.energy_factory(hardware) if (cfg.energy_factory and hardware) else None
                    if sampler:
                        sampler.start()
                    try:
                        if cfg.meter and base_url:
                            with meters.MeteringProxy(base_url, bind=cfg.meter_bind) as proxy:
                                url = proxy.url if task["kind"] == "rubric" else _advertise(proxy.url, cfg.meter_advertise)
                                result = _invoke(backend, harness, task, setup, endpoint, url, job, repeats)
                            meter = meters.summarize(proxy.records)
                        else:
                            result = _invoke(backend, harness, task, setup, endpoint, base_url, job, repeats)
                            meter = None
                    except models.Deferred as exc:
                        if sampler:
                            sampler.stop()
                        stopped = f"judges rate limited; deferred: {exc}"
                        counts["not_run_deferred"] = counts.get("not_run_deferred", 0) + 1
                        break
                    measured = sampler.stop() if sampler else None
                    results = result if isinstance(result, list) else [result]
                    for index, res in enumerate(results):
                        trial_meter = meter if index == 0 else None
                        usage = _merge_usage(res, trial_meter)
                        cost, cost_source = budgets.price_trial(setup.get("price"), usage)
                        spend.charge(cost)
                        rec = {
                            "run_id": cfg.run_id, "setup": setup["id"], "condition_sha256": cond["condition_sha256"],
                            "unit": task["name"], "unit_repeat": repeat,
                            "task": task["name"], "task_sha256": task["sha256"], "split": task["meta"]["split"],
                            "work_type": task["meta"]["work_type"], "source": task["meta"].get("source"),
                            "admission": task["admission"], "repeat": repeat if repeat else res.get("epoch", 1),
                            "sample": res.get("sample"), "attempt": attempt,
                            "retry_of": attempt - 1 if attempt > 1 else None, "rerun_reason": rerun_reason,
                            "outcome": res["outcome"], "reward": res.get("reward"), "error": res.get("error"),
                            "timings": res.get("timings", {}), "usage": usage, "cost_usd": cost,
                            "cost_source": cost_source, "meter": trial_meter,
                            "meter_scope": ("task (all samples)" if isinstance(result, list) and trial_meter else
                                            "trial" if trial_meter else None),
                            "started_at": started, "finished_at": now(), "artifacts": res.get("artifacts"),
                            "energy": measured if index == 0 else None,
                        }
                        if res.get("grading"):
                            rec.update(grading=res["grading"], criteria_met=res.get("criteria_met"),
                                       judge_agreement=res.get("judge_agreement"), turns=res.get("turns"),
                                       judges=[{k: v for k, v in j.items() if k != "criteria"}
                                               for j in res.get("judges", [])])
                            if res.get("transcript"):
                                path = run_dir / "rubric" / f"{job}.json"
                                path.parent.mkdir(exist_ok=True)
                                path.write_text(json.dumps(res["transcript"], indent=1) + "\n")
                                rec["artifacts"] = {"rubric_transcript": str(path)}
                        if harness["runner"] == "inspect":
                            rec["repeat"] = res.get("epoch", 1)
                            rec["task"] = f"{task['name']}#{res.get('sample')}" if res.get("sample") else task["name"]
                        record(rec)
                    counts["run"] += 1
                    errored = all(r["outcome"] == "error" for r in results)
                    if not errored or attempt > cfg.retry_errors:
                        break
    summary = {**counts, "spent_usd": round(spend.spent, 6), "unpriced_trials": spend.unpriced, "stopped": stopped,
               "finished_at": now()}
    meta["summary"] = summary
    prior_meta.write_text(json.dumps(meta, indent=1, sort_keys=True) + "\n")
    return meta


def _invoke(backend, harness, task, setup, endpoint, base_url, job, repeats):
    if task["kind"] != "rubric" and harness["runner"] == "inspect":
        return backend.run(task["inspect_task"], setup, endpoint, base_url, job, epochs=repeats)
    return backend.run(task["dir"], setup, endpoint, harness, base_url, job)
