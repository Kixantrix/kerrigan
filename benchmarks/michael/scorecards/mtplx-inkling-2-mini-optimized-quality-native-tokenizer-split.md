# Inkling-2-mini (local, native config, split tools) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, research-cs-speech-stack, research-serverless-cost-v2, review-conflict-predictor-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `mtplx-inkling-2-mini-optimized-quality-native-tokenizer-split`
- **Deployment:** local laptop
- **Conditions/epochs:** MB-R3/local-laptop/v16, MB-R3/local-laptop/v21, MB-R3/local-laptop/v22c
- **Overall:** 21/24 (69%–96%) across 24 tasks; pass@1 88%
- **Outcomes:** 21 pass, 3 model fail, 0 budget noncompletion, 8 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 21/24 tasks
- **Verified time:** median [IQR] 222s [138–265]
- **Tokens per run (in / out):** 490,116 / 18,646
- **Throughput per request (median [p10–p90]):** input 960 [282–1678] tok/s, output 74 [56–109] tok/s; cached 96% of prompt tokens; TTFT 0.35s (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** Implement × medium, Implement × small
- **Avoid it for:** Review and repair × medium, Understand and plan × small

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 1 | 1/1 (21%–100%) | 249s | 359,689 / 16,488 |
| Experiment × large | 1 | 1/1 (21%–100%) | 248s | 271,806 / 16,432 |
| Experiment × medium | 1 | 1/1 (21%–100%) | 222s | 291,733 / 13,524 |
| Experiment × small | 1 | 1/1 (21%–100%) | 80s | 115,214 / 6,779 |
| Implement × medium | 6 | 6/6 (61%–100%) | 254s | 649,203 / 20,710 |
| Implement × small | 3 | 3/3 (44%–100%) | 221s | 208,592 / 17,665 |
| Operate × small | 1 | 1/1 (21%–100%) | 61s | 80,323 / 3,318 |
| Orchestrate × large | 1 | 0/1 (0%–79%) | — | 1,429,344 / 43,047 |
| Orchestrate × medium | 1 | 1/1 (21%–100%) | 201s | 306,582 / 15,027 |
| Research × medium | 1 | 1/1 (21%–100%) | 116s | 100,787 / 7,635 |
| Research × small | 2 | 2/2 (34%–100%) | 99s | 116,976 / 7,090 |
| Review and repair × medium | 3 | 2/3 (21%–94%) | 722s | 1,113,920 / 35,227 |
| Understand and plan × small | 2 | 1/2 (9%–91%) | 352s | 355,304 / 14,062 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `wrong-domain-rule` | 1 | orchestrate-sl-sim-phase-one repeat 1 (MB-R3/local-laptop/v16) |
| `ignored-existing-state` | 1 | plan-dashboard-waves-v2 repeat 1 (MB-R3/local-laptop/v16) |
| `model-failure-unclassified` | 1 | review-conflict-predictor-v4 repeat 1 (MB-R3/local-laptop/v21) |

## Quality panel

3 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Local co-tenancy: resident idle Colima/pa-dev-postgres; sleep-affected timings excluded; never pooled with cloud.
- Overall combines local adapter epochs (v9b, v9d, v12b) that share the 64 KiB input cap; v12b also passes multiple tool calls and raised the protocol event-count cap. Per-epoch cells are in the matrix; later epochs run concurrently with cloud cohorts.
- harness-blocked: Mac attribution guard: design-alethiometer-gear-mesh, vhs-room-registry-sync-v2. Their 32,768-output reruns (v22c, v24, v26) were stopped by the Local AI setup owner guard before or during the first task, and the guard's revision failed offline review (no live attempt), so no further Mac window runs. Harness-blocked, not model failures; gear-mesh v26 ran 18.7 s and is unscored, vhs-v2 never ran.
- Includes the v22c supplement: tasks capped at 16,384 output tokens were rerun with a disclosed 32,768-token output budget (native cap raised by a global live setting and restored; input guardrail 212,992); there a cap hit counts as runaway generation (model failure).
- 8 unscored physical attempt(s) (harness/environment), excluded from rates: design-alethiometer-gear-mesh (output-cap policy: 16,384-token per-request output cap reach); orchestrate-voice-integration-v5 (output-cap policy: 16,384-token per-request output cap reach); review-conflict-predictor-v4 (output-cap policy: 16,384-token per-request output cap reach); vhs-room-registry-sync-v2 (scratch:scratch_identity_changed); design-alethiometer-gear-mesh (output-cap policy: 16,384-token per-request output cap reach); orchestrate-voice-integration-v5 (output-cap policy: 16,384-token per-request output cap reach); vhs-room-registry-sync-v2 (output-cap policy: 16,384-token per-request output cap reach); design-alethiometer-gear-mesh (external-stop-file)
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
