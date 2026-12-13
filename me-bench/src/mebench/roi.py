"""ROI view and delegation matrix (ME-011). Pure functions over report rows, so the math is unit-testable.

Local cost per pass = (amortised hardware for the hours the box was busy + metered energy x electricity rate)
/ passes, where amortisation = purchase / (lifetime years x 8,760 h x utilisation). Payback compares the
local setup with the cheapest cloud setup of equal or better pass rate: monthly savings = (cloud cost per pass
- local energy cost per pass) x passes the box can do per month at that utilisation.
"""

from __future__ import annotations

from mebench.metrics import wilson

HOURS_PER_YEAR = 8760.0
HOURS_PER_MONTH = 730.0


def amortised_per_hour(economics: dict) -> float:
    return economics["purchase_usd"] / (economics["lifetime_years"] * HOURS_PER_YEAR * economics.get("utilisation", 1.0))


def local_cost(row: dict, economics: dict) -> dict:
    """Cost per pass for a hardware-priced row. ``row`` needs passes, busy_hours and energy_wh (None = unmeasured)."""
    hours = row["busy_hours"]
    hardware = amortised_per_hour(economics) * hours
    rate = economics.get("electricity_usd_per_kwh")
    energy = row["energy_wh"] / 1000 * rate if row.get("energy_wh") is not None and rate is not None else None
    out = {"amortised_usd_per_hour": round(amortised_per_hour(economics), 4), "busy_hours": round(hours, 4),
           "hardware_usd": round(hardware, 4), "energy_usd": None if energy is None else round(energy, 6)}
    if not row["passes"]:
        return {**out, "cost_per_pass_usd": None, "note": "no passes"}
    total = hardware + (energy or 0.0)
    out["cost_per_pass_usd"] = round(total / row["passes"], 4)
    out["energy_cost_per_pass_usd"] = None if energy is None else round(energy / row["passes"], 6)
    if energy is None:
        out["note"] = "energy unmeasured: hardware amortisation only"
    return out


def payback(local_row: dict, economics: dict, local: dict, cloud_rows: dict[str, dict]) -> dict:
    """Payback against the cheapest cloud row with pass rate >= the local row's."""
    rate = local_row.get("pass_rate")
    eligible = {label: r for label, r in cloud_rows.items()
                if r.get("pass_rate") is not None and rate is not None and r["pass_rate"] >= rate
                and r.get("cost_per_pass_usd") is not None}
    if not eligible:
        return {"versus": None, "note": "no cloud setup at equal or better pass rate with a known cost"}
    label, cloud = min(eligible.items(), key=lambda kv: kv[1]["cost_per_pass_usd"])
    marginal = local.get("energy_cost_per_pass_usd") or 0.0
    saving = cloud["cost_per_pass_usd"] - marginal
    hours_per_pass = local["busy_hours"] / local_row["passes"] if local_row["passes"] else None
    if not hours_per_pass:
        return {"versus": label, "note": "no passes"}
    passes_per_month = economics.get("utilisation", 1.0) * HOURS_PER_MONTH / hours_per_pass
    monthly = saving * passes_per_month
    out = {"versus": label, "cloud_cost_per_pass_usd": cloud["cost_per_pass_usd"],
           "saving_per_pass_usd": round(saving, 4), "passes_per_month": round(passes_per_month, 1),
           "monthly_saving_usd": round(monthly, 2)}
    if monthly <= 0:
        return {**out, "payback_months": None, "note": "never pays back at this utilisation"}
    return {**out, "payback_months": round(economics["purchase_usd"] / monthly, 1)}


def delegation(work_types: dict, costs: dict[str, float | None], *, min_trials: int = 5,
               established_trials: int = 10) -> dict:
    """Per work type: the recommended setup and its evidence tier.

    Candidates statistically tied with the best pass rate (their Wilson upper bound reaches the best point
    estimate) are compared on cost per pass and the cheapest known one wins. Tiers: insufficient when the
    recommendation has fewer than ``min_trials``; established when it has at least ``established_trials`` and
    its Wilson lower bound beats every other setup's pass rate; provisional otherwise.
    """
    matrix = {}
    for work_type, cells in sorted(work_types.items()):
        stats = {label: (c["passes"], c["trials"], c["passes"] / c["trials"]) for label, c in cells.items() if c["trials"]}
        if not stats:
            continue
        best_rate = max(rate for _, _, rate in stats.values())
        tied = [label for label, (p, n, _) in stats.items() if (wilson(p, n) or (0, 0))[1] >= best_rate]
        priced = [label for label in tied if costs.get(label) is not None]
        if priced:
            pick = min(priced, key=lambda label: (costs[label], -stats[label][2]))
            reason = "cheapest among setups statistically tied for best" if len(tied) > 1 else "best pass rate"
        else:
            pick = max(tied, key=lambda label: (stats[label][2], stats[label][1]))
            reason = "best pass rate (costs unknown)"
        passes, trials, rate = stats[pick]
        others = [r for label, (_, _, r) in stats.items() if label != pick]
        low = (wilson(passes, trials) or (0, 0))[0]
        if trials < min_trials:
            tier = "insufficient"
        elif trials >= established_trials and all(low > r for r in others):
            tier = "established"
        else:
            tier = "provisional"
        runner_up = max(((label, s[2]) for label, s in stats.items() if label != pick), key=lambda x: x[1], default=None)
        matrix[work_type] = {"recommended": pick, "tier": tier, "reason": reason, "pass_rate": round(rate, 4),
                             "trials": trials, "cost_per_pass_usd": costs.get(pick),
                             "runner_up": runner_up[0] if runner_up else None}
    return matrix
