# Qwen 3.8 27B (local, native config, split tools) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, research-cs-speech-stack, research-serverless-cost-v2, review-conflict-predictor-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `mtplx-qwen38-27b-optimized-speed-split`
- **Deployment:** local laptop
- **Conditions/epochs:** MB-R3/local-laptop/v16q, MB-R3/local-laptop/v17q
- **Overall:** 6/9 (35%–88%) across 8 tasks; pass@1 67%
- **Outcomes:** 6 pass, 0 model fail, 3 budget noncompletion, 1 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 5/8 tasks
- **Verified time:** median [IQR] 326s [267–527]
- **Tokens per run (in / out):** 106,825 / 18,431
- **Throughput per request (median [p10–p90]):** input 499 [234–641] tok/s, output 45 [37–68] tok/s; cached 93% of prompt tokens; TTFT 1.29s (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** no work type with ≥3 runs at ≥90% yet
- **Avoid it for:** Implement × small

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 1 | 0/1 (0%–79%) | — | 67,260 / 34,670 |
| Experiment × small | 2 | 2/2 (34%–100%) | 432s | 177,777 / 20,248 |
| Implement × small | 3 | 2/3 (21%–94%) | 449s | 103,567 / 17,937 |
| Operate × small | 1 | 1/1 (21%–100%) | 134s | 103,743 / 5,826 |
| Review and repair × medium | 1 | 0/1 (0%–79%) | — | 44,001 / 17,908 |
| Understand and plan × small | 1 | 1/1 (21%–100%) | 367s | 80,168 / 13,170 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `budget-noncompletion` | 3 | cs-mismatch-stage-authority-v2 repeat 1 (MB-R3/local-laptop/v17q) |

## Quality panel

3 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Local co-tenancy: resident idle Colima/pa-dev-postgres; sleep-affected timings excluded; never pooled with cloud.
- Overall combines local adapter epochs (v9b, v9d, v12b) that share the 64 KiB input cap; v12b also passes multiple tool calls and raised the protocol event-count cap. Per-epoch cells are in the matrix; later epochs run concurrently with cloud cohorts.
- 1 unscored physical attempt(s) (harness/environment), excluded from rates: status (runtime:fetch failed)
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
