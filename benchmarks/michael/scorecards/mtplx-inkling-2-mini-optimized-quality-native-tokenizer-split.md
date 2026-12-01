# Inkling-2-mini (local, native config, split tools) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, research-cs-speech-stack, research-serverless-cost-v2, review-conflict-predictor-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `mtplx-inkling-2-mini-optimized-quality-native-tokenizer-split`
- **Deployment:** local laptop
- **Conditions/epochs:** MB-R3/local-laptop/v16
- **Overall:** 12/17 (47%–87%) across 17 tasks; pass@1 71%
- **Outcomes:** 12 pass, 2 model fail, 3 budget noncompletion, 1 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 12/17 tasks
- **Verified time:** median [IQR] 235s [177–259]
- **Tokens per run (in / out):** 321,711 / 18,059
- **Throughput per request (median [p10–p90]):** input 1105 [302–1766] tok/s, output 75 [60–111] tok/s; cached 96% of prompt tokens; TTFT 0.35s (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** Implement × medium, Implement × small
- **Avoid it for:** Design × medium, Review and repair × medium

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 2 | 1/2 (9%–91%) | 249s | 206,168 / 16,828 |
| Experiment × large | 1 | 1/1 (21%–100%) | 248s | 271,806 / 16,432 |
| Experiment × small | 1 | 1/1 (21%–100%) | 80s | 115,214 / 6,779 |
| Implement × medium | 3 | 3/3 (44%–100%) | 265s | 520,075 / 24,698 |
| Implement × small | 3 | 3/3 (44%–100%) | 221s | 208,592 / 17,665 |
| Operate × small | 1 | 1/1 (21%–100%) | 61s | 80,323 / 3,318 |
| Orchestrate × large | 1 | 0/1 (0%–79%) | — | 1,429,344 / 43,047 |
| Orchestrate × medium | 1 | 0/1 (0%–79%) | — | 123,171 / 17,337 |
| Research × medium | 1 | 1/1 (21%–100%) | 116s | 100,787 / 7,635 |
| Review and repair × medium | 2 | 1/2 (9%–91%) | 336s | 341,439 / 20,554 |
| Understand and plan × small | 1 | 0/1 (0%–79%) | — | 67,230 / 10,607 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `budget-noncompletion` | 3 | design-alethiometer-gear-mesh repeat 1 (MB-R3/local-laptop/v16) |
| `wrong-domain-rule` | 1 | orchestrate-sl-sim-phase-one repeat 1 (MB-R3/local-laptop/v16) |
| `ignored-existing-state` | 1 | plan-dashboard-waves-v2 repeat 1 (MB-R3/local-laptop/v16) |

## Quality panel

5 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Local co-tenancy: resident idle Colima/pa-dev-postgres; sleep-affected timings excluded; never pooled with cloud.
- Overall combines local adapter epochs (v9b, v9d, v12b) that share the 64 KiB input cap; v12b also passes multiple tool calls and raised the protocol event-count cap. Per-epoch cells are in the matrix; later epochs run concurrently with cloud cohorts.
- 1 unscored physical attempt(s) (harness/environment), excluded from rates: vhs-room-registry-sync-v2 (scratch:scratch_identity_changed)
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
