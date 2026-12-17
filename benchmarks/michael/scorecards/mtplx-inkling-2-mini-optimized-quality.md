# Inkling-2-mini (local, earlier hybrid config) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `mtplx-inkling-2-mini-optimized-quality`
- **Deployment:** local laptop
- **Harness:** bench client (local adapter: Copilot CLI's tool set, own agent loop/prompting/history)
- **Conditions/epochs:** MB-R3/local-laptop/v12b, MB-R3/local-laptop/v13a, MB-R3/local-laptop/v13b, MB-R3/local-laptop/v14, MB-R3/local-laptop/v9b, MB-R3/local-laptop/v9c, MB-R3/local-laptop/v9d
- **Overall:** 11/17 (41%–83%) across 10 tasks; pass@1 65%
- **Outcomes:** 11 pass, 6 model fail, 0 budget noncompletion, 18 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 9/10 tasks
- **Verified time:** median [IQR] 133s [99–158]; 1 host-sleep timing(s) excluded
- **Tokens per run (in / out):** 100,622 / 7,652
- **Throughput per request (median [p10–p90]):** input 1186 [424–1926] tok/s, output 93 [61–126] tok/s; cached 93% of prompt tokens; TTFT 0.36s (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** no work type with ≥3 runs at ≥90% yet
- **Avoid it for:** Experiment × small, Operate × small, Review and repair × medium, Understand and plan × small

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 1 | 1/1 (21%–100%) | — | 348,494 / 15,256 |
| Experiment × small | 2 | 1/2 (9%–91%) | 92s | 61,448 / 5,856 |
| Implement × medium | 1 | 0/1 (0%–79%) | — | 14,406 / 4,899 |
| Implement × small | 6 | 5/6 (44%–97%) | 142s | 122,239 / 9,622 |
| Operate × small | 2 | 1/2 (9%–91%) | 31s | 22,249 / 888 |
| Research × medium | 1 | 1/1 (21%–100%) | 81s | 102,176 / 5,573 |
| Review and repair × medium | 2 | 1/2 (9%–91%) | 159s | 90,726 / 4,552 |
| Understand and plan × small | 2 | 1/2 (9%–91%) | 177s | 81,604 / 12,018 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `premature-stop-without-edit` | 4 | cs-mismatch-stage-authority-v2 repeat 1 (MB-R3/local-laptop/v9d) |
| `ignored-existing-state` | 1 | plan-dashboard-waves-v2 repeat 1 (MB-R3/local-laptop/v9d) |
| `model-failure-unclassified` | 1 | selfhost-redeploy-state repeat 1 (MB-R3/local-laptop/v14) |

## Quality panel

6 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Local co-tenancy: resident idle Colima/pa-dev-postgres; sleep-affected timings excluded; never pooled with cloud.
- Overall combines local adapter epochs (v9b, v9d, v12b) that share the 64 KiB input cap; v12b also passes multiple tool calls and raised the protocol event-count cap. Per-epoch cells are in the matrix; later epochs run concurrently with cloud cohorts.
- 18 unscored physical attempt(s) (harness/environment), excluded from rates: status (runtime:local_parallel_tools_denied); status (scratch:scratch_scan:spawnSync /Library/Developer/CommandLin); emv-thumbnails-gallery-v3 (runtime:local_native_tool_failed); foal-meadow-regression-review-v2 (harness-cap: input-admission unavailable (64 KiB input-JSON ); review-conflict-predictor-v4 (environment: host sleep during inference (runtime:The operat); validator (harness-cap: input-admission unavailable (64 KiB input-JSON ); design-alethiometer-gear-mesh (output-cap policy: 16,384-token per-request output cap reach); foal-meadow-regression-review-v2 (harness-cap: input-admission unavailable (64 KiB input-JSON ); kerrigan-plan-conflict-queue-v4 (harness-cap: input-admission unavailable (64 KiB input-JSON ); kirkland-compose-adoption (harness-cap: input-admission unavailable (64 KiB input-JSON ); orchestrate-sl-sim-phase-one (harness-cap: input-admission unavailable (64 KiB input-JSON ); review-conflict-predictor-v4 (runtime:local_native_tool_failed); te-baseline-eval (harness-cap: input-admission unavailable (64 KiB input-JSON ); vhs-room-registry-sync-v2 (harness-cap: input-admission unavailable (64 KiB input-JSON ); kirkland-compose-adoption (harness-cap: input-admission unavailable (64 KiB input-JSON ); review-conflict-predictor-v4 (output-cap policy: 16,384-token per-request output cap reach); design-alethiometer-case-v4 (harness-cap: input-admission unavailable (64 KiB input-JSON ); foal-meadow-regression-review-v2 (external-stop-file)
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
