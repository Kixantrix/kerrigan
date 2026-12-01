# Inkling-2-mini (home Strix, Strata SQv2-20+DFlash2, split tools) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, research-cs-speech-stack, research-serverless-cost-v2, review-conflict-predictor-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `inkling-2-mini-sq-20-home-strix`
- **Deployment:** self-hosted infrastructure
- **Conditions/epochs:** MB-R3/home-strix/ai02-v1
- **Overall:** 12/14 (60%–96%) across 14 tasks; pass@1 86%
- **Outcomes:** 12 pass, 2 model fail, 0 budget noncompletion, 5 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 12/14 tasks
- **Verified time:** median [IQR] 368s [240–459]
- **Tokens per run (in / out):** 243,551 / 14,172
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / 38.1 kJ per run (remote GPU package power, amdgpu hwmon at 1 Hz × request wall time; excludes the client Mac)
- **Use it for:** Implement × small
- **Avoid it for:** Review and repair × medium

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 1 | 1/1 (21%–100%) | 454s | 250,902 / 14,692 |
| Experiment × large | 1 | 1/1 (21%–100%) | 383s | 256,954 / 12,856 |
| Experiment × small | 1 | 1/1 (21%–100%) | 231s | 119,024 / 7,824 |
| Implement × medium | 2 | 2/2 (34%–100%) | 522s | 235,517 / 19,072 |
| Implement × small | 3 | 3/3 (44%–100%) | 253s | 133,646 / 9,962 |
| Operate × small | 1 | 1/1 (21%–100%) | 80s | 47,173 / 2,106 |
| Orchestrate × medium | 1 | 1/1 (21%–100%) | 471s | 221,801 / 15,018 |
| Research × medium | 1 | 1/1 (21%–100%) | 180s | 68,582 / 6,194 |
| Review and repair × medium | 2 | 1/2 (9%–91%) | 622s | 725,214 / 29,727 |
| Understand and plan × small | 1 | 0/1 (0%–79%) | — | 122,871 / 12,227 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `ignored-existing-state` | 1 | plan-dashboard-waves-v2 repeat 1 (MB-R3/home-strix/ai02-v1) |
| `unsupported-defect-claim` | 1 | review-conflict-predictor-v4 repeat 1 (MB-R3/home-strix/ai02-v1) |

## Quality panel

2 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Home-lab Strix Halo box (Ryzen AI Max+ 395, 112 GiB GTT) over Tailscale; the bench drove an already-running server and never managed it. Weights/quant and drafter differ from the Mac MTPLX pack (see name), so this row is never pooled with Mac or cloud rows. Thinking on / reasoning medium as on the Mac split row; reasoning observed, effort level not characterised.
- Same budgets and 22 tasks as the Mac Inkling split row, including its 192 KiB input-JSON admission cap; tasks that reach the cap are unscored, not model budget failures.
- 5 unscored physical attempt(s) (harness/environment), excluded from rates: design-alethiometer-gear-mesh (harness-cap: input-admission unavailable (192 KiB input-JSON); foal-meadow-regression-review-v2 (harness-cap: input-admission unavailable (192 KiB input-JSON); kirkland-compose-adoption (harness-cap: input-admission unavailable (192 KiB input-JSON); orchestrate-sl-sim-phase-one (harness-cap: input-admission unavailable (192 KiB input-JSON); vhs-room-registry-sync-v2 (harness-cap: input-admission unavailable (192 KiB input-JSON)
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
