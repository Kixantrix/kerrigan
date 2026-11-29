# Qwen 3.8 27B (local, native config, split tools) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, review-conflict-predictor-v3, yv-relevance-instrument-v2.

- **Model ID:** `mtplx-qwen38-27b-optimized-speed-split`
- **Deployment:** local laptop
- **Conditions/epochs:** MB-R3/local-laptop/v16q
- **Overall:** 1/1 (21%–100%) across 1 tasks; pass@1 100%
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 1/1 tasks
- **Verified time:** median [IQR] 580s
- **Tokens per run (in / out):** 235,069 / 24,332
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** no work type with ≥3 runs at ≥90% yet
- **Avoid it for:** no work type with ≥2 runs below 67%

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Experiment × small | 1 | 1/1 (21%–100%) | 580s | 235,069 / 24,332 |

## Failure patterns

None observed in scored runs.

## Quality panel

0 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Local co-tenancy: resident idle Colima/pa-dev-postgres; sleep-affected timings excluded; never pooled with cloud.
- Overall combines local adapter epochs (v9b, v9d, v12b) that share the 64 KiB input cap; v12b also passes multiple tool calls and raised the protocol event-count cap. Per-epoch cells are in the matrix; later epochs run concurrently with cloud cohorts.
- 1 unscored physical attempt(s) (harness/environment), excluded from rates: status (runtime:fetch failed)
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
