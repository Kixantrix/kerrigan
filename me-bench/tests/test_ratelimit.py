"""Judge pacing: sequential, minimum spacing, 429 backoff 120/300/600/900 s, then defer (no real waiting)."""

import email.message
import urllib.error

import pytest
from test_admit import ScriptedAuditor, config, make_task, store  # noqa: F401 (store is a fixture)
from test_attribution import CAUSES, Judge, panel, scenario  # noqa: F401
from test_runner import env  # noqa: F401

from mebench import admit, attribution, config as cfgmod, models, receipts


class Clock:
    def __init__(self):
        self.now, self.slept = 0.0, []

    def sleep(self, seconds):
        self.slept.append(round(seconds, 3))
        self.now += seconds

    def __call__(self):
        return self.now


def limiter(**kwargs):
    clock = Clock()
    return models.RateLimiter(sleep=clock.sleep, clock=clock, **kwargs), clock


def http_429(retry_after=None):
    headers = email.message.Message()
    if retry_after:
        headers["Retry-After"] = retry_after
    return urllib.error.HTTPError("http://x", 429, "Too Many Requests", headers, None)


def test_calls_are_spaced():
    lim, clock = limiter()
    lim.call(lambda: "a")
    clock.now += 5
    lim.call(lambda: "b")
    assert clock.slept == [25.0] and lim.calls == 2


def test_429_backs_off_then_succeeds():
    lim, clock = limiter()
    outcomes = [http_429(), http_429(), "ok"]

    def fn():
        item = outcomes.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    assert lim.call(fn) == "ok"
    assert clock.slept == [120.0, 300.0]  # backoff already exceeds the 30 s spacing


def test_429_exhausts_backoff_then_defers_everything():
    lim, clock = limiter()
    calls = []

    def fn():
        calls.append(1)
        raise http_429()

    with pytest.raises(models.Deferred):
        lim.call(fn)
    assert clock.slept == [120.0, 300.0, 600.0, 900.0] and len(calls) == 5
    with pytest.raises(models.Deferred):
        lim.call(lambda: "never")
    assert len(calls) == 5


def test_retry_after_longer_than_backoff_is_respected():
    lim, clock = limiter(backoff_s=(10.0,))
    outcomes = [http_429("50"), "ok"]

    def fn():
        item = outcomes.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    assert lim.call(fn) == "ok" and clock.slept == [40.0, 10.0]


def test_other_errors_are_not_retried():
    lim, _ = limiter()
    with pytest.raises(urllib.error.HTTPError):
        lim.call(lambda: (_ for _ in ()).throw(urllib.error.HTTPError("u", 500, "x", None, None)))
    assert lim.deferred is None


def test_spacing_is_a_profile_setting():
    import yaml
    prof = cfgmod.validate({**yaml.safe_load(cfgmod.example_text()), "judges": {"min_spacing_s": 5,
                                                                                  "backoff_s": [1, 2]}})
    lim = models.limiter_for(prof)
    assert (lim.min_spacing_s, lim.backoff_s) == (5, (1, 2))
    assert models.limiter_for({}).min_spacing_s == 30.0


class RateLimited:
    model = "rl"

    def complete(self, messages):
        raise http_429()


def test_admission_defers_when_judges_are_rate_limited(store):  # noqa: F811
    lim, _ = limiter()
    cfg = config(None, models.LimitedClient(ScriptedAuditor(), lim), models.LimitedClient(RateLimited(), lim))
    task = make_task(store, "t", "Write area.")
    receipt = admit.admit_task(task, cfg)
    assert receipt["decision"] == {"state": "provisional",
                                   "reasons": ["deferred: judge rate limit; rerun `me-bench admit` later"]}
    later = config(None, ScriptedAuditor(), ScriptedAuditor())
    assert admit.admit_task(task, later)["decision"]["state"] == "admitted"  # provisional is not cached


def test_attribution_defers_without_writing_receipts(scenario):  # noqa: F811
    env, _, _ = scenario
    lim, _ = limiter()
    run_dir = env["tmp"] / "results" / "r1"
    cfg = attribution.AttributionConfig(attributors=[
        attribution.Attributor("a", "anthropic", models.LimitedClient(Judge(CAUSES), lim)),
        attribution.Attributor("b", "openai", models.LimitedClient(RateLimited(), lim))])
    new = attribution.attribute_run(run_dir, {}, cfg)
    assert all(r["method"] == "deterministic" for r in new) and cfg.deferred == 3
    retry = attribution.attribute_run(run_dir, {}, panel())
    assert {r["cause"] for r in retry} == {"task", "model"} and len(retry) == 3
