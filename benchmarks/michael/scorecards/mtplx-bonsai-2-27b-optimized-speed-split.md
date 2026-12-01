# Bonsai 2 27B (local, native config, split tools) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, research-cs-speech-stack, research-serverless-cost-v2, review-conflict-predictor-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `mtplx-bonsai-2-27b-optimized-speed-split`
- **Deployment:** local laptop
- **Conditions/epochs:** MB-R3/local-laptop/v17b
- **Overall:** 4/10 (17%–69%) across 10 tasks; pass@1 40%
- **Outcomes:** 4 pass, 1 model fail, 5 budget noncompletion, 1 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 4/10 tasks
- **Verified time:** median [IQR] 742s [574–913]
- **Tokens per run (in / out):** 245,072 / 26,263
- **Throughput per request (median [p10–p90]):** input 440 [207–751] tok/s, output 49 [36–70] tok/s; cached 97% of prompt tokens; TTFT 1.01s (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** no work type with ≥3 runs at ≥90% yet
- **Avoid it for:** Implement × small, Review and repair × medium

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 1 | 0/1 (0%–79%) | — | 10,375 / 16,615 |
| Experiment × small | 1 | 1/1 (21%–100%) | 796s | 458,510 / 37,665 |
| Implement × medium | 1 | 0/1 (0%–79%) | — | 9,911 / 16,738 |
| Implement × small | 3 | 1/3 (6%–79%) | 688s | 412,364 / 32,254 |
| Operate × small | 1 | 1/1 (21%–100%) | 231s | 116,313 / 10,340 |
| Review and repair × medium | 2 | 1/2 (9%–91%) | 1262s | 304,765 / 33,914 |
| Understand and plan × small | 1 | 0/1 (0%–79%) | — | 8,986 / 16,680 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `budget-noncompletion` | 5 | design-alethiometer-case-v4 repeat 1 (MB-R3/local-laptop/v17b) |
| `model-failure-unclassified` | 1 | status repeat 1 (MB-R3/local-laptop/v17b) |

## Quality panel

6 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Local co-tenancy: resident idle Colima/pa-dev-postgres; sleep-affected timings excluded; never pooled with cloud.
- Overall combines local adapter epochs (v9b, v9d, v12b) that share the 64 KiB input cap; v12b also passes multiple tool calls and raised the protocol event-count cap. Per-epoch cells are in the matrix; later epochs run concurrently with cloud cohorts.
- 1 unscored physical attempt(s) (harness/environment), excluded from rates: foal-meadow-regression-review-v2 (harness-cap: input-admission unavailable (64 KiB input-JSON )
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
