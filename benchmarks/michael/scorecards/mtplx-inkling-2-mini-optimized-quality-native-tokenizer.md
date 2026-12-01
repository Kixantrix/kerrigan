# Inkling-2-mini (local, native/tokenizer config) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, research-cs-speech-stack, research-serverless-cost-v2, review-conflict-predictor-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `mtplx-inkling-2-mini-optimized-quality-native-tokenizer`
- **Deployment:** local laptop
- **Conditions/epochs:** MB-R3/local-laptop/v15
- **Overall:** 7/17 (22%–64%) across 17 tasks; pass@1 41%
- **Outcomes:** 7 pass, 8 model fail, 2 budget noncompletion, 1 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 7/17 tasks
- **Verified time:** median [IQR] 270s [127–369]
- **Tokens per run (in / out):** 303,483 / 15,149
- **Throughput per request (median [p10–p90]):** input 1059 [259–1770] tok/s, output 82 [56–114] tok/s; cached 97% of prompt tokens; TTFT 0.41s (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** no work type with ≥3 runs at ≥90% yet
- **Avoid it for:** Design × medium, Implement × medium, Implement × small, Review and repair × medium

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 2 | 1/2 (9%–91%) | 136s | 84,750 / 13,752 |
| Experiment × large | 1 | 0/1 (0%–79%) | — | 2,499 / 108 |
| Experiment × small | 1 | 0/1 (0%–79%) | — | 2,039 / 108 |
| Implement × medium | 3 | 2/3 (21%–94%) | 530s | 466,803 / 24,903 |
| Implement × small | 3 | 2/3 (21%–94%) | 280s | 197,876 / 14,974 |
| Operate × small | 1 | 0/1 (0%–79%) | — | 1,945 / 108 |
| Orchestrate × large | 1 | 0/1 (0%–79%) | — | 2,343,564 / 43,530 |
| Orchestrate × medium | 1 | 0/1 (0%–79%) | — | 168,591 / 14,639 |
| Research × medium | 1 | 1/1 (21%–100%) | 79s | 77,785 / 4,892 |
| Review and repair × medium | 2 | 1/2 (9%–91%) | 270s | 164,672 / 17,798 |
| Understand and plan × small | 1 | 0/1 (0%–79%) | — | 69,915 / 11,423 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `model-failure-unclassified` | 3 | emv-thumbnails-gallery-v3 repeat 1 (MB-R3/local-laptop/v15) |
| `budget-noncompletion` | 2 | design-alethiometer-gear-mesh repeat 1 (MB-R3/local-laptop/v15) |
| `premature-stop-without-edit` | 2 | selfhost-redeploy-state repeat 1 (MB-R3/local-laptop/v15) |
| `wrong-domain-rule` | 1 | orchestrate-sl-sim-phase-one repeat 1 (MB-R3/local-laptop/v15) |
| `unsupported-defect-claim` | 1 | orchestrate-voice-integration-v5 repeat 1 (MB-R3/local-laptop/v15) |
| `ignored-existing-state` | 1 | plan-dashboard-waves-v2 repeat 1 (MB-R3/local-laptop/v15) |

## Quality panel

10 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Local co-tenancy: resident idle Colima/pa-dev-postgres; sleep-affected timings excluded; never pooled with cloud.
- Overall combines local adapter epochs (v9b, v9d, v12b) that share the 64 KiB input cap; v12b also passes multiple tool calls and raised the protocol event-count cap. Per-epoch cells are in the matrix; later epochs run concurrently with cloud cohorts.
- 1 unscored physical attempt(s) (harness/environment), excluded from rates: vhs-room-registry-sync-v2 (harness-cap: input-admission unavailable (64 KiB input-JSON )
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
