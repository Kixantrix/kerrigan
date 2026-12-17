# Bonsai 2 27B (local, native config, split tools) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `mtplx-bonsai-2-27b-optimized-speed-split`
- **Deployment:** local laptop
- **Harness:** bench client (local adapter: Copilot CLI's tool set, own agent loop/prompting/history)
- **Conditions/epochs:** MB-R3/local-laptop/v17b
- **Overall:** 4/5 (38%–96%) across 5 tasks; pass@1 80%
- **Outcomes:** 4 pass, 1 model fail, 0 budget noncompletion, 6 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 4/5 tasks
- **Verified time:** median [IQR] 742s [574–913]
- **Tokens per run (in / out):** 477,898 / 35,783
- **Throughput per request (median [p10–p90]):** input 386 [199–644] tok/s, output 48 [35–70] tok/s; cached 98% of prompt tokens; TTFT 0.62s (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** no work type with ≥3 runs at ≥90% yet
- **Avoid it for:** Implement × small

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Experiment × small | 1 | 1/1 (21%–100%) | 796s | 458,510 / 37,665 |
| Implement × small | 2 | 1/2 (9%–91%) | 688s | 613,334 / 40,068 |
| Operate × small | 1 | 1/1 (21%–100%) | 231s | 116,313 / 10,340 |
| Review and repair × medium | 1 | 1/1 (21%–100%) | 1262s | 587,997 / 50,775 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `model-failure-unclassified` | 1 | status repeat 1 (MB-R3/local-laptop/v17b) |

## Quality panel

1 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Local co-tenancy: resident idle Colima/pa-dev-postgres; sleep-affected timings excluded; never pooled with cloud.
- Overall combines local adapter epochs (v9b, v9d, v12b) that share the 64 KiB input cap; v12b also passes multiple tool calls and raised the protocol event-count cap. Per-epoch cells are in the matrix; later epochs run concurrently with cloud cohorts.
- 6 unscored physical attempt(s) (harness/environment), excluded from rates: design-alethiometer-case-v4 (output-cap policy: 16,384-token per-request output cap reach); emv-thumbnails-gallery-v3 (output-cap policy: 16,384-token per-request output cap reach); foal-meadow-regression-review-v2 (harness-cap: input-admission unavailable (64 KiB input-JSON ); plan-dashboard-waves-v2 (output-cap policy: 16,384-token per-request output cap reach); review-conflict-predictor-v4 (output-cap policy: 16,384-token per-request output cap reach); validator (output-cap policy: 16,384-token per-request output cap reach)
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
