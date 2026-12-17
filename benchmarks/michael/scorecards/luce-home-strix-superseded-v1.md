# luce-home-strix-superseded-v1 scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `luce-home-strix-superseded-v1`
- **Deployment:** self-hosted infrastructure
- **Harness:** bench client (local adapter: Copilot CLI's tool set, own agent loop/prompting/history)
- **Conditions/epochs:** MB-R3/home-strix-fullctx/ai01-fullctx-v1, MB-R3/home-strix-fullctx/ai01-fullctx-v1b, MB-R3/home-strix-fullctx/ai01-fullctx-v1c, MB-R3/home-strix-fullctx/ai01-fullctx-v1d, MB-R3/home-strix-fullctx/ai01-fullctx-v1e, MB-R3/home-strix/ai01-v1
- **Overall:** 14/16 (64%–97%) across 16 tasks; pass@1 88%
- **Outcomes:** 14 pass, 1 model fail, 1 budget noncompletion, 7 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 14/16 tasks
- **Verified time:** median [IQR] 457s [295–818]
- **Tokens per run (in / out):** 1,034,528 / 34,257
- **Throughput per request (median [p10–p90]):** input 401 [170–705] tok/s, output 57 [34–89] tok/s; cached 98% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / 87.0 kJ per run (remote GPU package power, amdgpu hwmon at 1 Hz × request wall time; excludes the client Mac)
- **Use it for:** Implement × medium, Implement × small
- **Avoid it for:** Design × medium

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 2 | 1/2 (9%–91%) | 519s | 1,942,999 / 69,411 |
| Experiment × large | 1 | 1/1 (21%–100%) | 463s | 370,521 / 18,546 |
| Experiment × small | 1 | 1/1 (21%–100%) | 266s | 189,677 / 9,959 |
| Implement × medium | 3 | 3/3 (44%–100%) | 664s | 686,034 / 31,056 |
| Implement × small | 3 | 3/3 (44%–100%) | 447s | 302,329 / 16,566 |
| Operate × large | 1 | 1/1 (21%–100%) | 2795s | 4,358,468 / 94,134 |
| Operate × small | 1 | 1/1 (21%–100%) | 138s | 73,986 / 3,725 |
| Orchestrate × large | 1 | 1/1 (21%–100%) | 2388s | 3,380,672 / 76,848 |
| Research × medium | 1 | 1/1 (21%–100%) | 237s | 136,963 / 8,310 |
| Review and repair × medium | 1 | 1/1 (21%–100%) | 870s | 934,378 / 31,299 |
| Understand and plan × small | 1 | 0/1 (0%–79%) | — | 256,696 / 23,598 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `ignored-existing-state` | 1 | plan-dashboard-waves-v2 repeat 1 (MB-R3/home-strix/ai01-v1) |
| `budget-noncompletion` | 1 | design-alethiometer-gear-mesh repeat 1 (MB-R3/home-strix-fullctx/ai01-fullctx-v1b) |

## Quality panel

2 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Home-lab Strix Halo box (Ryzen AI Max+ 395, 112 GiB GTT) over Tailscale; the bench drove an already-running server and never managed it. Weights/quant and drafter differ from the Mac MTPLX pack (see name), so this row is never pooled with Mac or cloud rows. Thinking on / reasoning medium as on the Mac split row; reasoning observed, effort level not characterised.
- Merged row: the capped windows used the Mac row's 192 KiB input-JSON admission cap; the tasks it blocked were rerun as a disclosed full-context supplement (byte cap removed, native 229,376-token guardrail, everything else frozen). The cap only gated admission and never changed a fitted run, so the supplement's runs fill those tasks here.
- 7 unscored physical attempt(s) (harness/environment), excluded from rates: design-alethiometer-gear-mesh (harness-cap: input-admission unavailable (192 KiB input-JSON); foal-meadow-regression-review-v2 (harness-cap: input-admission unavailable (192 KiB input-JSON); kirkland-compose-adoption (harness-cap: input-admission unavailable (192 KiB input-JSON); orchestrate-sl-sim-phase-one (harness-cap: input-admission unavailable (192 KiB input-JSON); review-conflict-predictor-v4 (harness-cap: input-admission unavailable (192 KiB input-JSON); vhs-room-registry-sync-v2 (harness-cap: input-admission unavailable (192 KiB input-JSON); review-conflict-predictor-v4 (runtime:The operation was aborted due to timeout)
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
