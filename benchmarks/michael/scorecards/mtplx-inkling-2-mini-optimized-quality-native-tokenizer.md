# Inkling-2-mini (local, native/tokenizer config) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `mtplx-inkling-2-mini-optimized-quality-native-tokenizer`
- **Deployment:** local laptop
- **Harness:** bench client (local adapter: Copilot CLI's tool set, own agent loop/prompting/history)
- **Conditions/epochs:** MB-R3/local-laptop/v15
- **Overall:** 7/14 (27%–73%) across 14 tasks; pass@1 50%
- **Outcomes:** 7 pass, 7 model fail, 0 budget noncompletion, 3 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 7/14 tasks
- **Verified time:** median [IQR] 270s [127–369]
- **Tokens per run (in / out):** 349,900 / 14,845
- **Throughput per request (median [p10–p90]):** input 1017 [244–1759] tok/s, output 82 [54–114] tok/s; cached 97% of prompt tokens; TTFT 0.41s (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** no work type with ≥3 runs at ≥90% yet
- **Avoid it for:** Implement × medium, Implement × small

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 1 | 1/1 (21%–100%) | 136s | 109,390 / 9,605 |
| Experiment × large | 1 | 0/1 (0%–79%) | — | 2,499 / 108 |
| Experiment × small | 1 | 0/1 (0%–79%) | — | 2,039 / 108 |
| Implement × medium | 3 | 2/3 (21%–94%) | 530s | 466,803 / 24,903 |
| Implement × small | 3 | 2/3 (21%–94%) | 280s | 197,876 / 14,974 |
| Operate × small | 1 | 0/1 (0%–79%) | — | 1,945 / 108 |
| Orchestrate × large | 1 | 0/1 (0%–79%) | — | 2,343,564 / 43,530 |
| Research × medium | 1 | 1/1 (21%–100%) | 79s | 77,785 / 4,892 |
| Review and repair × medium | 1 | 1/1 (21%–100%) | 270s | 297,434 / 18,419 |
| Understand and plan × small | 1 | 0/1 (0%–79%) | — | 69,915 / 11,423 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `model-failure-unclassified` | 3 | emv-thumbnails-gallery-v3 repeat 1 (MB-R3/local-laptop/v15) |
| `premature-stop-without-edit` | 2 | selfhost-redeploy-state repeat 1 (MB-R3/local-laptop/v15) |
| `wrong-domain-rule` | 1 | orchestrate-sl-sim-phase-one repeat 1 (MB-R3/local-laptop/v15) |
| `ignored-existing-state` | 1 | plan-dashboard-waves-v2 repeat 1 (MB-R3/local-laptop/v15) |

## Quality panel

7 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Local co-tenancy: resident idle Colima/pa-dev-postgres; sleep-affected timings excluded; never pooled with cloud.
- Overall combines local adapter epochs (v9b, v9d, v12b) that share the 64 KiB input cap; v12b also passes multiple tool calls and raised the protocol event-count cap. Per-epoch cells are in the matrix; later epochs run concurrently with cloud cohorts.
- 3 unscored physical attempt(s) (harness/environment), excluded from rates: design-alethiometer-gear-mesh (output-cap policy: 16,384-token per-request output cap reach); review-conflict-predictor-v4 (output-cap policy: 16,384-token per-request output cap reach); vhs-room-registry-sync-v2 (harness-cap: input-admission unavailable (64 KiB input-JSON )
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
