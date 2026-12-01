# Inkling-2-mini (home Strix, Lucebox IQ4_NL+DSpark, split tools) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, research-cs-speech-stack, research-serverless-cost-v2, review-conflict-predictor-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `luce-home-strix`
- **Deployment:** self-hosted infrastructure
- **Conditions/epochs:** MB-R3/home-strix/ai01-v1
- **Overall:** 11/13 (58%–96%) across 13 tasks; pass@1 85%
- **Outcomes:** 11 pass, 2 model fail, 0 budget noncompletion, 6 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 11/13 tasks
- **Verified time:** median [IQR] 447s [265–491]
- **Tokens per run (in / out):** 321,347 / 17,896
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / 39.4 kJ per run (remote GPU package power, amdgpu hwmon at 1 Hz × request wall time; excludes the client Mac)
- **Use it for:** Implement × small
- **Avoid it for:** no work type with ≥2 runs below 67%

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 1 | 1/1 (21%–100%) | 519s | 395,330 / 20,645 |
| Experiment × large | 1 | 1/1 (21%–100%) | 463s | 370,521 / 18,546 |
| Experiment × small | 1 | 1/1 (21%–100%) | 266s | 189,677 / 9,959 |
| Implement × medium | 2 | 2/2 (34%–100%) | 523s | 234,714 / 20,852 |
| Implement × small | 3 | 3/3 (44%–100%) | 447s | 302,329 / 16,566 |
| Operate × small | 1 | 1/1 (21%–100%) | 138s | 73,986 / 3,725 |
| Orchestrate × medium | 1 | 0/1 (0%–79%) | — | 443,551 / 25,169 |
| Research × medium | 1 | 1/1 (21%–100%) | 237s | 136,963 / 8,310 |
| Review and repair × medium | 1 | 1/1 (21%–100%) | 870s | 934,378 / 31,299 |
| Understand and plan × small | 1 | 0/1 (0%–79%) | — | 256,696 / 23,598 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `unsupported-defect-claim` | 1 | orchestrate-voice-integration-v5 repeat 1 (MB-R3/home-strix/ai01-v1) |
| `ignored-existing-state` | 1 | plan-dashboard-waves-v2 repeat 1 (MB-R3/home-strix/ai01-v1) |

## Quality panel

2 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Home-lab Strix Halo box (Ryzen AI Max+ 395, 112 GiB GTT) over Tailscale; the bench drove an already-running server and never managed it. Weights/quant and drafter differ from the Mac MTPLX pack (see name), so this row is never pooled with Mac or cloud rows. Thinking on / reasoning medium as on the Mac split row; reasoning observed, effort level not characterised.
- Same budgets and 22 tasks as the Mac Inkling split row, including its 192 KiB input-JSON admission cap; tasks that reach the cap are unscored, not model budget failures.
- 6 unscored physical attempt(s) (harness/environment), excluded from rates: design-alethiometer-gear-mesh (harness-cap: input-admission unavailable (192 KiB input-JSON); foal-meadow-regression-review-v2 (harness-cap: input-admission unavailable (192 KiB input-JSON); kirkland-compose-adoption (harness-cap: input-admission unavailable (192 KiB input-JSON); orchestrate-sl-sim-phase-one (harness-cap: input-admission unavailable (192 KiB input-JSON); review-conflict-predictor-v4 (harness-cap: input-admission unavailable (192 KiB input-JSON); vhs-room-registry-sync-v2 (harness-cap: input-admission unavailable (192 KiB input-JSON)
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
