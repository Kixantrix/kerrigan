"""Scorecards are generated from verified records, compare latest versions and never pool local with cloud."""
from benchmarks.michael.matrix import generate, pooled
from benchmarks.michael.scorecards import generate as scorecards


def row(model, task, repeat, *, passed=True, time=10, deployment="cloud", condition="R3", modes=(), **extra):
    return {"task": task, "repeat": repeat, "model": model, "deployment_class": deployment,
            "condition": condition, "tool_host": "test", "round": "v3", "family": "Implement",
            "size": {"tier": "small"}, "resolved": passed, "completion_seconds": time if passed else None,
            "tokens": {"inputTokens": 100, "outputTokens": 10}, "cost": None, "peak_memory_bytes": None,
            "energy_joules": None, "failure_modes": list(modes), "condition_sha256": "a" * 64,
            "source_sha256": "b" * 64, "ledger_source": "synthetic", **extra}


def render(records):
    value = generate.build(records)
    value["pooled_routing"] = pooled.pooled(records)
    return scorecards.build(records, value, blind=(25, 0))


def test_scorecards_compare_latest_versions_and_disclose_selection_and_unknowns():
    records = [row("gemini-4-neon", "fixture-v2", r, time=5 + r) for r in range(1, 4)]
    records += [row("gemini-4-neon", "fixture", 1, passed=False, modes=["spec-misread"])]
    records += [row("claude-sonnet-5.5", "fixture-v2", r, passed=r != 2, modes=() if r != 2 else ["spec-misread"])
                for r in range(1, 4)]
    cards, table = render(records)
    gemini = cards["gemini-4-neon"]
    assert "3/3" in gemini and "spec-misread" not in gemini  # superseded v1 failure excluded
    assert "superseded versions excluded here (still in the matrix): fixture." in gemini
    assert "Selection role in admission" in gemini and "25 passed, 0 failed" in gemini
    assert "**pass^3:** 1/1 tasks" in gemini
    assert "**Cost:** unknown" in gemini and "**Peak memory / energy:** unknown / unknown" in gemini
    sonnet = cards["claude-sonnet-5.5"]
    assert "`spec-misread` | 1 | fixture-v2 repeat 2 (R3)" in sonnet
    gemini_row = next(l.replace("| ★ [", "| [", 1) for l in table.splitlines() if l.replace("| ★ [", "| [", 1).startswith("| [Gemini 4 Neon]"))
    assert gemini_row.startswith("| [Gemini 4 Neon](gemini-4-neon.md) | cloud | 100% | tasks: 1/1, repeats: 3 | — |")
    assert "| 3/3" in gemini_row
    listing = table[table.index("## All runs"):]
    assert listing.index("Claude Sonnet 5.5") < listing.index("Gemini 4 Neon")


def test_local_scorecard_is_separate_and_excludes_sleep_timing():
    records = [row("claude-sonnet-5.5", "fixture", r) for r in range(1, 4)]
    local = "mtplx-inkling-2-mini-optimized-quality"
    records += [row(local, "fixture", 1, time=500, deployment="local laptop", condition="L/v9d",
                    timing_excluded="host-sleep"),
                row(local, "fixture", 2, time=40, deployment="local laptop", condition="L/v9d")]
    cards, table = render(records)
    assert "local laptop" in cards[local] and "never pooled with cloud" in cards[local]
    assert "median [IQR] 40s; 1 host-sleep timing(s) excluded" in cards[local]
    assert "| [Inkling-2-mini (local, earlier hybrid config)](" + local + ".md) | local laptop | 100% | tasks fitted: 1/1, repeats: 2 |" in table.replace("| ★ [", "| [")


def test_committed_scorecards_match_generation():
    records, sources = generate.default_records()
    value = generate.build(records)
    value["pooled_routing"] = pooled.pooled(records)
    value["sources"] = sources
    cards, table = scorecards.build(records, value, scorecards.blind_record(
        generate.ROOT / "benchmarks/michael/curriculum"))
    assert (scorecards.HERE / "overview.md").read_text() == table
    for model, text in cards.items():
        assert (scorecards.HERE / f"{model}.md").read_text() == text


def test_anchors_never_feed_routing_and_report_raw_and_adjusted():
    rows = [row("gpt-6.2-astra", "fixture", r) for r in range(1, 4)]
    anchors = [row("gpt-6.2-astra", "anchor-x", r, passed=r != 3,
                   modes=() if r != 3 else ["anchor-overspecified"]) for r in range(1, 4)]
    for a in anchors:
        a["family"] = generate.ANCHOR_FAMILY
    records = rows + anchors
    value = generate.build(records)
    assert value["recommendations"]["Public anchor × small"]["status"] == "not routed (public anchor)"
    assert all(not column.startswith("Public anchor") for column in pooled.pooled(records)["recommendations"])
    cards, table = render(records)
    card = cards["gpt-6.2-astra"]
    assert "**Overall:** 3/3" in card  # anchors stay out of the overall rate
    assert "**Raw (upstream-comparable):** 2/3" in card and "**Adjusted:** 2/2" in card
    assert "| 2/3 / 2/2 |" in table and "host-architecture-unavailable" in table


def test_generation_needs_no_anchor_cache(tmp_path, monkeypatch):
    from benchmarks.michael.tasks import curriculum
    monkeypatch.setattr(curriculum, "CACHE_ROOT", tmp_path / "absent")
    records, sources = generate.default_records()
    value = generate.build(records)
    value["pooled_routing"] = pooled.pooled(records)
    value["sources"] = sources
    import json
    assert json.loads((generate.HERE / "matrix.json").read_text()) == value
    cards, table = scorecards.build(records, value, scorecards.blind_record(
        generate.ROOT / "benchmarks/michael/curriculum"))
    assert (scorecards.HERE / "overview.md").read_text() == table


def test_local_strict_is_primary_and_recovered_is_shown_beside_it():
    local = "mtplx-inkling-2-mini-optimized-quality"
    records = [row(local, "fixture", 1, passed=False, deployment="local laptop", condition="L/v14",
                   modes=["premature-stop-without-edit"], tool_call_recovered=True),
               row(local, "fixture", 2, deployment="local laptop", condition="L/v14")]
    cards, _ = render(records)
    assert "**Overall:** 1/2" in cards[local]
    assert "**Strict / with tool-call recovery:** 1/2 / 2/2" in cards[local]


def test_matched_score_averages_per_task_over_repeats_and_flags_pending_reruns():
    records = [row("gpt-6.2-sol", "a", 1), row("gpt-6.2-sol", "b", 1, passed=False, modes=["spec-misread"]),
               row("claude-sonnet-5.5", "a", 1), row("claude-sonnet-5.5", "a", 2, passed=False, modes=["spec-misread"]),
               row("claude-sonnet-5.5", "a", 3), row("claude-sonnet-5.5", "b", 1)]
    value = generate.build(records)
    value["pooled_routing"] = pooled.pooled(records)
    value["sources"] = [{"prior_attempts": [
        {"task": "c", "model": "gpt-6.2-sol", "status": "ungraded", "closes_scheduled_slot": True},
        {"task": "b", "model": "claude-sonnet-5.5", "status": "task-caused", "closes_scheduled_slot": True}]}]
    _, table = scorecards.build(records, value)
    # Sonnet: task a = 2/3, task b = 1/1 -> (0.667 + 1) / 2 = 83%; raw attempts 3/4.
    sonnet_row = next(l.replace("| ★ [", "| [", 1) for l in table.splitlines() if l.replace("| ★ [", "| [", 1).startswith("| [Claude Sonnet 5.5]"))
    assert sonnet_row.startswith("| [Claude Sonnet 5.5](claude-sonnet-5.5.md) | cloud | 83% | tasks: 2/2, repeats: 1–3 | 1 excluded: task fault |")
    assert "| 3/4" in sonnet_row
    sol_row = next(l.replace("| ★ [", "| [", 1) for l in table.splitlines() if l.replace("| ★ [", "| [", 1).startswith("| [GPT 6.2 Sol]"))
    assert sol_row.startswith("| [GPT 6.2 Sol](gpt-6.2-sol.md) | cloud | 50% | tasks: 2/2, repeats: 1 | 1 pending rerun |")
    assert "| 1/2" in sol_row
    assert "Raw attempt counts differ because" in table


def test_cost_reconciliation_against_dated_rates_flags_over_fifteen_percent(monkeypatch):
    monkeypatch.setitem(scorecards.PRICES["rates"], "fixture-model",
                        {"input": 1000.0, "cache_read": 100.0, "cache_write": 1250.0, "output": 5000.0})
    def priced(cost, reasoning=0):
        r = row("fixture-model", "t", 1)
        r["token_breakdown"] = {"uncached_input": 1000, "cache_read": 10000, "cache_write": 0,
                                "output": 200, "reasoning": reasoning}
        r["cost"] = cost
        return r
    exact = (1000 * 1000 + 10000 * 100 + 200 * 5000) * 1e-9 * 0.01
    check = scorecards.reconcile([priced(exact)], "fixture-model")
    assert abs(check["difference"]) < 1e-9 and not check["flag"] and not check["reasoningSeparate"]
    separate = scorecards.reconcile([priced(exact + 100 * 5000 * 1e-11, reasoning=100)], "fixture-model")
    assert separate["reasoningSeparate"] and abs(separate["difference"]) < 1e-9
    assert scorecards.reconcile([priced(exact * 1.5)], "fixture-model")["flag"]


def test_committed_cloud_costs_reconcile_within_fifteen_percent():
    records, sources = generate.default_records()
    cloud = {}
    for r in records:
        if r["deployment_class"] == "cloud":
            cloud.setdefault(r["model"], []).append(r)
    checks = {m: scorecards.reconcile(rows, m) for m, rows in cloud.items()}
    assert {m for m, c in checks.items() if c and c["flag"]} == set()


def test_matched_cost_averages_per_task_and_marks_missing_tasks_incomplete():
    def r(task, resolved, cost):
        x = row("m", task, 1)
        x.update(resolved=resolved, cost=cost, completion_seconds=10.0)
        x["tokens"] = {"inputTokens": 100, "outputTokens": 10}
        return x
    # Task a: three cheap runs; task b: one expensive run. Raw per-run mean would be 0.4; matched is 0.55.
    rows = [r("a", True, 0.1), r("a", True, 0.1), r("a", False, 0.1), r("b", True, 1.0)]
    m = scorecards.matched_metrics(rows, ["a", "b"])
    assert m["cost"] == "$0.550 (2/2 tasks)" and m["suite"] == "$1.10"
    assert m["per_pass"] == f"${1.1 / (2 / 3 + 1):.3f}"
    partial = scorecards.matched_metrics(rows, ["a", "b", "c"])
    assert "incomplete" in partial["cost"] and partial["suite"].endswith("(incomplete)")
    assert "(2/3 tasks)" in partial["tokens"]
    unmeasured = [r("a", True, None)]
    assert scorecards.matched_metrics(unmeasured, ["a"])["cost"] == "unknown"


def test_how_to_choose_ties_on_correctness_marks_frontier_and_flags_weak_work_types():
    tasks = [f"t{i}" for i in range(8)]
    def runs(model, passes, time, price, family="Implement"):
        out = []
        for i, task in enumerate(tasks):
            for repeat in (1, 2, 3):
                out.append(row(model, task, repeat, passed=(i * 3 + repeat) <= passes, time=time,
                               cost=price, family=family))
        return out
    fast = runs("fast", 24, 10, 0.5)
    cheap = runs("cheap", 24, 50, 0.1)
    dominated = runs("dominated", 24, 60, 0.6)
    weak = runs("weak", 6, 20, 0.05, family="Review")
    cards = [scorecards.summarize(m, rows, []) for m, rows in
             (("fast", fast), ("cheap", cheap), ("dominated", dominated), ("weak", weak))]
    text = "\n".join(scorecards.choose_section(cards, tasks))
    table = {line.split(" | ")[0][2:]: line for line in text.splitlines() if line.startswith("| ")}
    assert table["fast"].endswith("★ |") and table["cheap"].endswith("★ |")
    assert not table["dominated"].endswith("★ |")
    assert "weak" not in table and "Not tied (clearly lower correctness): weak" in text
    assert "Cost per verified pass" in text and "failed attempts included" in text


def test_local_server_configurations_are_separate_rows():
    local = "mtplx-inkling-2-mini-optimized-quality"
    records = [row(local, "fixture", 1, deployment="local laptop", condition="MB-R3/local-laptop/v14"),
               row(local, "fixture", 1, passed=False, deployment="local laptop", condition="MB-R3/local-laptop/v15")]
    cards, table = render(records)
    assert set(cards) == {local, local + "-native-tokenizer"}
    assert "Inkling-2-mini (local, native/tokenizer config)" in table
    assert "Inkling-2-mini (local, earlier hybrid config)" in table
