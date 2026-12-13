"""Cost: pricing a trial from usage, estimating a plan before it starts, and enforcing ``max_cost_usd``."""

from __future__ import annotations

DEFAULT_ESTIMATE = {"input_tokens": 200_000, "output_tokens": 10_000}


def price_trial(price: dict | None, usage: dict) -> tuple[float | None, str]:
    """(cost USD or None, source). Never returns 0 for an unknown cost."""
    if not price:
        if usage.get("cost_usd") is not None:
            return usage["cost_usd"], "agent-reported"
        return None, "unpriced"
    mode = price["mode"]
    if mode == "per-token":
        inp, out = usage.get("input_tokens"), usage.get("output_tokens")
        if inp is None or out is None:
            return None, "tokens unknown"
        cached = usage.get("cached_input_tokens") or 0
        cached_rate = price.get("cached_input_usd_per_mtok", price["input_usd_per_mtok"])
        cost = ((inp - cached) * price["input_usd_per_mtok"] + cached * cached_rate
                + out * price["output_usd_per_mtok"]) / 1e6
        return round(cost, 6), "per-token price"
    if mode == "credits":
        credits = usage.get("credits")
        if credits is None:
            return None, "credits not reported"
        return round(credits * price["usd_per_credit"], 6), "credits"
    return None, "hardware (amortised in the ROI view)"


def estimate(price: dict | None, trials: int, per_trial: dict | None = None) -> float | None:
    """Upper-bound-ish estimate for ``trials`` trials; None when the setup can't be priced up front."""
    if not price or price["mode"] != "per-token":
        return None
    per_trial = {**DEFAULT_ESTIMATE, **(per_trial or {})}
    cost, _ = price_trial(price, {**per_trial, "cached_input_tokens": 0})
    return round(cost * trials, 4)


class Budget:
    def __init__(self, cap: float | None):
        self.cap, self.spent, self.unpriced = cap, 0.0, 0

    def charge(self, cost: float | None) -> None:
        if cost is None:
            self.unpriced += 1
        else:
            self.spent += cost

    @property
    def exhausted(self) -> bool:
        return self.cap is not None and self.spent >= self.cap
