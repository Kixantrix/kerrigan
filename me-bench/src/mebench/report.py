"""``me-bench report``: per-setup scorecard from one or more run directories (Markdown + JSON).

Per setup and frozen condition: pass rate with Wilson 95% CI, median time to a verified result,
input (prefill) and output (decode) tok/s, cached %, cost per pass and energy per pass. A metric
without a measurement is n/a, never zero. Public-eval tasks are reported in their own section and
never pooled with private tasks. Harness/infrastructure errors are excluded from pass rates and listed.
"""

from __future__ import annotations

import json
from pathlib import Path

from mebench import attribution, roi
from mebench.metrics import median, wilson

SECTIONS = (("private", "Your tasks"),
            ("rubric", "Judge-graded rubric tasks (graded by a model panel, not tests; never pooled)"),
            ("public-eval", "Public evals (separate; never pooled)"))


def section_of(t: dict) -> str:
    if t.get("source") == "public-eval":
        return "public-eval"
    return "rubric" if t.get("grading") == "judge-panel" else "private"


def load(run_dirs: list[Path]) -> tuple[list[dict], list[dict]]:
    runs, trials = [], []
    for run_dir in map(Path, run_dirs):
        runs.append({**json.loads((run_dir / "run.json").read_text()), "_attributions": attribution.load(run_dir)})
        path = run_dir / "trials.jsonl"
        if path.exists():
            trials += [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    return runs, trials


def final_attempts(trials: list[dict]) -> list[dict]:
    last: dict[tuple, dict] = {}
    for t in trials:
        key = (t["run_id"], t["condition_sha256"], t["task"], t["repeat"])
        if key not in last or t["attempt"] >= last[key]["attempt"]:
            last[key] = t
    return list(last.values())


def _weighted_rate(meters: list[dict], tokens: str, rate: str) -> float | None:
    pairs = [(m[tokens], m[rate]) for m in meters if m.get(tokens) and m.get(rate)]
    if not pairs:
        return None
    return round(sum(n for n, _ in pairs) / sum(n / r for n, r in pairs), 2)


def row(trials: list[dict], attempts: list[dict], causes: dict[str, str] | None = None) -> dict:
    causes = causes or {}
    cause_of = lambda t: causes.get(attribution.trial_key(t))  # noqa: E731
    scored = [t for t in trials if t["outcome"] in ("pass", "fail") and cause_of(t) != "harness"]
    passes = sum(t["outcome"] == "pass" for t in scored)
    ci = wilson(passes, len(scored))
    meters = [t["meter"] for t in attempts if t.get("meter")]
    usage = [t.get("usage") or {} for t in attempts]
    pairs = [(u.get("cached_input_tokens"), u.get("input_tokens")) for u in usage]
    known = [(c, i) for c, i in pairs if c is not None and i]
    costs = [t.get("cost_usd") for t in attempts]
    total_cost = None if not costs or any(c is None for c in costs) else round(sum(costs), 6)
    cost_note = None
    if total_cost is None:
        sources = sorted({t.get("cost_source") for t in attempts if t.get("cost_usd") is None})
        cost_note = ", ".join(s for s in sources if s) or "unpriced"
    return {
        "trials": len(scored), "passes": passes,
        "pass_rate": passes / len(scored) if scored else None,
        "pass_rate_ci95": list(ci) if ci else None,
        "errors_excluded": sum(t["outcome"] == "error" or cause_of(t) == "harness" for t in trials),
        "attribution": {c: sum(1 for t in trials if t["outcome"] != "pass" and cause_of(t) == c)
                        for c in ("model", "task", "harness", "unresolved")}
                       | {"unattributed": sum(1 for t in trials if t["outcome"] != "pass" and cause_of(t) is None)},
        "retries": sum(1 for t in attempts if t.get("retry_of")),
        "median_seconds_to_verified": median([(t.get("timings") or {}).get("total_s")
                                              for t in scored if t["outcome"] == "pass"]),
        "input_tok_s": _weighted_rate(meters, "input_tokens", "prefill_tok_s"),
        "output_tok_s": _weighted_rate(meters, "output_tokens", "decode_tok_s"),
        "ttft_s_median": median([m.get("ttft_s_median") for m in meters]),
        "cached_pct": round(100 * sum(c for c, _ in known) / sum(i for _, i in known), 1) if known else None,
        "total_cost_usd": total_cost,
        "cost_per_pass_usd": round(total_cost / passes, 4) if total_cost is not None and passes else None,
        "cost_note": cost_note if total_cost is None else (None if passes else "no passes"),
        **_energy(attempts, passes),
        "busy_hours": round(sum((t.get("timings") or {}).get("total_s") or 0 for t in attempts) / 3600, 6),
    }


def _energy(attempts: list[dict], passes: int) -> dict:
    readings = [t.get("energy") for t in attempts]
    measured = [e for e in readings if e and e.get("wh") is not None]
    if not readings or not measured:
        reasons = sorted({e.get("reason") for e in readings if e and e.get("reason")})
        return {"energy_wh": None, "energy_per_pass_wh": None, "energy_coverage": None,
                "energy_note": "no energy meter" if not any(readings) else "meter failed: " + "; ".join(reasons)}
    coverage = round(sum(e["coverage"] for e in measured) / len(measured), 3)
    if len(measured) < len(readings):
        return {"energy_wh": None, "energy_per_pass_wh": None, "energy_coverage": coverage,
                "energy_note": f"measured on {len(measured)}/{len(readings)} attempts"}
    total = sum(e["wh"] for e in measured)
    return {"energy_wh": round(total, 4), "energy_per_pass_wh": round(total / passes, 4) if passes else None,
            "energy_coverage": coverage, "energy_scope": measured[0].get("scope"),
            "energy_note": None if passes else "no passes"}


def weighted(report: dict, mix: dict) -> dict:
    """Pass rate per setup weighted by the user's work-type mix (shares renormalised over covered types)."""
    shares = mix.get("shares") or {}
    out = {}
    labels = sorted({label for cells in report["work_types"].values() for label in cells})
    for label in labels:
        covered = {w: s for w, s in shares.items() if report["work_types"].get(w, {}).get(label, {}).get("trials")}
        weight = sum(covered.values())
        if not weight:
            out[label] = {"pass_rate": None, "coverage": 0.0, "missing": sorted(shares)}
            continue
        rate = sum(s * report["work_types"][w][label]["passes"] / report["work_types"][w][label]["trials"]
                   for w, s in covered.items()) / weight
        out[label] = {"pass_rate": round(rate, 4), "coverage": round(weight, 4),
                      "missing": sorted(set(shares) - set(covered))}
    return out


def economics(report: dict, profile: dict) -> None:
    """ROI for hardware-priced rows and the delegation matrix (needs the profile's prices)."""
    setups = {s["id"]: s for s in profile.get("setups", [])}
    endpoints = {e["id"]: e for e in profile.get("endpoints", [])}
    hardware = {h["id"]: h for h in profile.get("hardware", [])}
    rows = report["sections"].get("private", {})
    costs, cloud, local = {}, {}, {}
    for label, r in rows.items():
        setup = setups.get(label.split("@")[0])
        if not setup:
            continue
        price = setup.get("price") or {}
        endpoint = endpoints.get(setup["endpoint"], {})
        box = hardware.get(endpoint.get("hardware"), {})
        if price.get("mode") == "hardware" and box.get("economics"):
            local[label] = (r, box)
        else:
            costs[label] = r["cost_per_pass_usd"]
            cloud[label] = r
    report["roi"] = {}
    for label, (r, box) in local.items():
        cost = roi.local_cost(r, box["economics"])
        costs[label] = cost["cost_per_pass_usd"]
        report["roi"][label] = {"hardware": box["id"], "assumed": bool(box["economics"].get("assumed")),
                                "assumption_note": box["economics"].get("note"), **cost,
                                "payback": roi.payback(r, box["economics"], cost, cloud)}
    report["delegation"] = roi.delegation(report["work_types"], costs)


def build(run_dirs: list[Path], mix: dict | None = None, profile: dict | None = None) -> dict:
    runs, trials = load(run_dirs)
    conditions = {}
    for run in runs:
        for setup_id, cond in run.get("conditions", {}).items():
            conditions[cond["condition_sha256"]] = cond
    causes = {k: a["cause"] for run in runs for k, a in run["_attributions"].items()}
    finals = final_attempts(trials)
    task_faults = {(a["trial_key"].split("|")[0], a["task"]) for run in runs for a in run["_attributions"].values()
                   if a["cause"] == "task"}
    excluded = [t for t in finals if (t["run_id"], t["task"]) in task_faults]
    finals = [t for t in finals if (t["run_id"], t["task"]) not in task_faults]
    trials = [t for t in trials if (t["run_id"], t["task"]) not in task_faults]
    report = {"runs": [r["run_id"] for r in runs], "sections": {}, "work_types": {}, "conditions": {},
              "disclosures": []}
    for key, _ in SECTIONS:
        in_section = lambda t, key=key: section_of(t) == key  # noqa: E731
        rows = {}
        for cond_sha in sorted({t["condition_sha256"] for t in finals if in_section(t)}):
            sel = [t for t in finals if t["condition_sha256"] == cond_sha and in_section(t)]
            att = [t for t in trials if t["condition_sha256"] == cond_sha and in_section(t)]
            label = f"{sel[0]['setup']}@{cond_sha[:8]}"
            rows[label] = row(sel, att, causes)
        if rows:
            report["sections"][key] = rows
    for run_id, task in sorted(task_faults):
        n = sum(1 for t in excluded if t["run_id"] == run_id and t["task"] == task)
        report["disclosures"].append(f"{run_id}: task {task} excluded for every setup ({n} trials): "
                                     "failure attributed to the task")
    for t in finals:
        if causes.get(attribution.trial_key(t)) == "harness":
            report["disclosures"].append(f"harness fault excluded: {t['setup']} {t['task']} r{t['repeat']} "
                                         f"(attempt {t['attempt']}; rerun with the same run id)")
    reruns = [t for t in trials if t.get("rerun_reason")]
    if reruns:
        report["disclosures"].append(f"{len(reruns)} trial(s) rerun after attribution: "
                                     + ", ".join(sorted({t["setup"] + " " + t["task"] for t in reruns})))
    non_pass = [t for t in finals if t["outcome"] != "pass"]
    attributed = [t for t in non_pass if causes.get(attribution.trial_key(t)) not in (None, "unresolved")]
    report["attribution_coverage"] = round(len(attributed) / len(non_pass), 3) if non_pass else None
    for t in finals:
        if t.get("source") == "public-eval" or t["outcome"] == "error" or causes.get(attribution.trial_key(t)) == "harness":
            continue
        cell = report["work_types"].setdefault(t["work_type"], {}).setdefault(
            f"{t['setup']}@{t['condition_sha256'][:8]}", {"trials": 0, "passes": 0})
        cell["trials"] += 1
        cell["passes"] += t["outcome"] == "pass"
    for sha, cond in conditions.items():
        report["conditions"][f"{cond['setup_id']}@{sha[:8]}"] = {
            "model": cond["model"], "recipe": (cond.get("recipe") or {}).get("id"),
            "sampling_profile": cond.get("sampling_profile"), "endpoint": cond["endpoint"]["id"],
            "harness": cond["harness"]["id"], "disclosures": cond.get("disclosures", []), "sha256": sha}
    setup_counts: dict[str, set] = {}
    for sha, cond in conditions.items():
        setup_counts.setdefault(cond["setup_id"], set()).add(sha)
    for setup_id, shas in sorted(setup_counts.items()):
        if len(shas) > 1:
            report["disclosures"].append(f"{setup_id} ran under {len(shas)} different conditions; rows are separate")
    for run in runs:
        for s in run.get("skipped_setups", []):
            report["disclosures"].append(f"{run['run_id']}: setup {s['setup']} skipped: {s['reason']}")
        for s in run.get("skipped_tasks", []):
            report["disclosures"].append(f"{run['run_id']}: task {s['task']} skipped: {s['reason']}")
        summary = run.get("summary") or {}
        if summary.get("stopped"):
            report["disclosures"].append(f"{run['run_id']}: stopped early: {summary['stopped']}")
    for t in finals:
        if t["outcome"] == "error" and causes.get(attribution.trial_key(t)) != "harness":
            report["disclosures"].append(f"error excluded: {t['setup']} {t['task']} r{t['repeat']}: {t.get('error')}")
    if any(t.get("admission") == "provisional" for t in finals):
        report["disclosures"].append("some tasks ran with provisional admission (--include-provisional)")
    if profile:
        economics(report, profile)
    if mix:
        report["mix"] = mix.get("shares")
        report["weighted"] = weighted(report, mix)
    return report


def _fmt(value, kind=""):
    if value is None:
        return "n/a"
    if kind == "pct":
        return f"{100 * value:.0f}%"
    if kind == "ci":
        return f"{100 * value[0]:.0f}–{100 * value[1]:.0f}%"
    if kind == "usd":
        return f"${value:.4f}" if value < 1 else f"${value:.2f}"
    if kind == "s":
        return f"{value:.0f} s" if value >= 10 else f"{value:.1f} s"
    return f"{value}"


def markdown(report: dict) -> str:
    lines = ["# Me-bench report", "", f"Runs: {', '.join(report['runs'])}", ""]
    for key, title in SECTIONS:
        rows = report["sections"].get(key)
        if not rows:
            continue
        lines += [f"## {title}", "",
                  "| Setup | Pass rate | 95% CI | n | Errors excl. | Median time to verified | In tok/s | "
                  "Out tok/s | Cached | Cost/pass | Energy/pass |",
                  "|---|---|---|---|---|---|---|---|---|---|---|"]
        for label, r in sorted(rows.items(), key=lambda kv: -(kv[1]["pass_rate"] or 0)):
            cost = _fmt(r["cost_per_pass_usd"], "usd")
            if r["cost_per_pass_usd"] is None and r["cost_note"]:
                cost = f"n/a ({r['cost_note']})"
            energy_cell = (f"{r['energy_per_pass_wh']:.2f} Wh ({r['energy_scope']}, {100 * r['energy_coverage']:.0f}% "
                           "coverage)" if r["energy_per_pass_wh"] is not None else f"n/a ({r['energy_note']})")
            lines.append(f"| {label} | {_fmt(r['pass_rate'], 'pct')} | {_fmt(r['pass_rate_ci95'], 'ci')} | "
                         f"{r['trials']} | {r['errors_excluded']} | {_fmt(r['median_seconds_to_verified'], 's')} | "
                         f"{_fmt(r['input_tok_s'])} | {_fmt(r['output_tok_s'])} | "
                         f"{'n/a' if r['cached_pct'] is None else str(r['cached_pct']) + '%'} | {cost} | "
                         f"{energy_cell} |")
        lines.append("")
    if report.get("attribution_coverage") is not None:
        lines += [f"Failures attributed (model / task / harness): {100 * report['attribution_coverage']:.0f}%", ""]
    if report.get("roi"):
        lines += ["## Return on investment (your hardware)", "",
                  "| Setup | Hardware | $/hour amortised | Cost/pass | vs cloud | Saving/pass | Monthly saving | Payback |",
                  "|---|---|---|---|---|---|---|---|"]
        for label, r in sorted(report["roi"].items()):
            p = r["payback"]
            months = f"{p['payback_months']} months" if p.get("payback_months") is not None else f"n/a ({p.get('note')})"
            lines.append(f"| {label} | {r['hardware']}{' (assumed prices)' if r.get('assumed') else ''} | "
                         f"${r['amortised_usd_per_hour']:.2f} | "
                         f"{_fmt(r['cost_per_pass_usd'], 'usd')}{' (' + r['note'] + ')' if r.get('note') else ''} | "
                         f"{p.get('versus') or 'n/a'} | {_fmt(p.get('saving_per_pass_usd'), 'usd')} | "
                         f"{_fmt(p.get('monthly_saving_usd'), 'usd')} | {months} |")
        notes = sorted({f"{r['hardware']}: {r['assumption_note']}" for r in report["roi"].values() if r.get("assumed")})
        if notes:
            lines += ["", "Assumptions (not measured or invoiced): " + "; ".join(notes)]
        lines.append("")
    if report.get("delegation"):
        lines += ["## Delegation matrix", "", "| Work type | Use | Tier | Pass rate (n) | Cost/pass | Runner-up | Why |",
                  "|---|---|---|---|---|---|---|"]
        for work_type, d in report["delegation"].items():
            lines.append(f"| {work_type} | {d['recommended']} | {d['tier']} | {_fmt(d['pass_rate'], 'pct')} "
                         f"({d['trials']}) | {_fmt(d['cost_per_pass_usd'], 'usd')} | {d['runner_up'] or '—'} | "
                         f"{d['reason']} |")
        lines.append("")
    if report.get("weighted"):
        lines += ["## Weighted by your work mix", "",
                  "Mix: " + ", ".join(f"{k} {100 * v:.0f}%" for k, v in sorted(report["mix"].items())), "",
                  "| Setup | Weighted pass rate | Mix covered | Work types with no results |", "|---|---|---|---|"]
        for label, w in sorted(report["weighted"].items(), key=lambda kv: -(kv[1]["pass_rate"] or 0)):
            lines.append(f"| {label} | {_fmt(w['pass_rate'], 'pct')} | {100 * w['coverage']:.0f}% | "
                         f"{', '.join(w['missing']) or '—'} |")
        lines.append("")
    if report["work_types"]:
        lines += ["## By work type (your tasks)", "", "| Work type | Setup | Passes / n |", "|---|---|---|"]
        for work_type, cells in sorted(report["work_types"].items()):
            for label, c in sorted(cells.items()):
                lines.append(f"| {work_type} | {label} | {c['passes']} / {c['trials']} |")
        lines.append("")
    lines += ["## Conditions", ""]
    for label, c in sorted(report["conditions"].items()):
        extra = f"; disclosures: {' '.join(c['disclosures'])}" if c["disclosures"] else ""
        lines.append(f"- **{label}**: model `{c['model']}`, recipe {c['recipe'] or 'n/a'}, sampling "
                     f"{c['sampling_profile'] or 'as configured'}, endpoint {c['endpoint']}, harness {c['harness']}"
                     f"{extra}")
    if report["disclosures"]:
        lines += ["", "## Disclosures", ""] + [f"- {d}" for d in report["disclosures"]]
    return "\n".join(lines) + "\n"
