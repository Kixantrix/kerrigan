# Qwen 3.8 27B (local, native config, split tools) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `mtplx-qwen38-27b-optimized-speed-split`
- **Deployment:** local laptop
- **Harness:** bench client (local adapter: Copilot CLI's tool set, own agent loop/prompting/history)
- **Conditions/epochs:** MB-R3/local-laptop/v16q, MB-R3/local-laptop/v17q
- **Overall:** 6/6 (61%–100%) across 5 tasks; pass@1 100%
- **Outcomes:** 6 pass, 0 model fail, 0 budget noncompletion, 4 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 5/5 tasks
- **Verified time:** median [IQR] 326s [267–527]
- **Tokens per run (in / out):** 139,688 / 16,096
- **Throughput per request (median [p10–p90]):** input 484 [231–660] tok/s, output 44 [37–71] tok/s; cached 95% of prompt tokens; TTFT 0.99s (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** no work type with ≥3 runs at ≥90% yet
- **Avoid it for:** no work type with ≥2 runs below 67%

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Experiment × small | 2 | 2/2 (34%–100%) | 432s | 177,777 / 20,248 |
| Implement × small | 2 | 2/2 (34%–100%) | 449s | 149,330 / 18,542 |
| Operate × small | 1 | 1/1 (21%–100%) | 134s | 103,743 / 5,826 |
| Understand and plan × small | 1 | 1/1 (21%–100%) | 367s | 80,168 / 13,170 |

## Failure patterns

None observed in scored runs.

## Quality panel

0 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Local co-tenancy: resident idle Colima/pa-dev-postgres; sleep-affected timings excluded; never pooled with cloud.
- Overall combines local adapter epochs (v9b, v9d, v12b) that share the 64 KiB input cap; v12b also passes multiple tool calls and raised the protocol event-count cap. Per-epoch cells are in the matrix; later epochs run concurrently with cloud cohorts.
- 4 unscored physical attempt(s) (harness/environment), excluded from rates: status (runtime:fetch failed); cs-mismatch-stage-authority-v2 (output-cap policy: 16,384-token per-request output cap reach); design-alethiometer-case-v4 (output-cap policy: 16,384-token per-request output cap reach); validator (output-cap policy: 16,384-token per-request output cap reach)
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
