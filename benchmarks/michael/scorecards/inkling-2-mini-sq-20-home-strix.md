# Inkling-2-mini (home Strix, Strata SQv2-20+DFlash2, split tools) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `inkling-2-mini-sq-20-home-strix`
- **Deployment:** self-hosted infrastructure
- **Harness:** bench client (local adapter: Copilot CLI's tool set, own agent loop/prompting/history)
- **Conditions/epochs:** MB-R3/home-strix-fullctx/ai02-fullctx-v1, MB-R3/home-strix-fullctx/ai02-fullctx-v1b, MB-R3/home-strix-fullctx/ai02-fullctx-v1c, MB-R3/home-strix-fullctx/ai02-fullctx-v1d, MB-R3/home-strix/ai02-v1
- **Overall:** 13/17 (53%–90%) across 17 tasks; pass@1 76%
- **Outcomes:** 13 pass, 3 model fail, 1 budget noncompletion, 5 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 13/17 tasks
- **Verified time:** median [IQR] 383s [242–618]
- **Tokens per run (in / out):** 716,442 / 25,466
- **Throughput per request (median [p10–p90]):** input 487 [88–1214] tok/s, output 39 [25–54] tok/s; cached 98% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / 84.4 kJ per run (remote GPU package power, amdgpu hwmon at 1 Hz × request wall time; excludes the client Mac)
- **Use it for:** Implement × medium, Implement × small
- **Avoid it for:** Design × medium, Review and repair × medium

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 2 | 1/2 (9%–91%) | 454s | 1,547,470 / 47,750 |
| Experiment × large | 1 | 1/1 (21%–100%) | 383s | 256,954 / 12,856 |
| Experiment × small | 1 | 1/1 (21%–100%) | 231s | 119,024 / 7,824 |
| Implement × medium | 3 | 3/3 (44%–100%) | 618s | 618,149 / 27,440 |
| Implement × small | 3 | 3/3 (44%–100%) | 253s | 133,646 / 9,962 |
| Operate × large | 1 | 1/1 (21%–100%) | 2704s | 2,455,169 / 67,889 |
| Operate × small | 1 | 1/1 (21%–100%) | 80s | 47,173 / 2,106 |
| Orchestrate × large | 1 | 0/1 (0%–79%) | — | 2,308,990 / 56,666 |
| Research × medium | 1 | 1/1 (21%–100%) | 180s | 68,582 / 6,194 |
| Review and repair × medium | 2 | 1/2 (9%–91%) | 622s | 725,214 / 29,727 |
| Understand and plan × small | 1 | 0/1 (0%–79%) | — | 122,871 / 12,227 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `unsupported-defect-claim` | 2 | review-conflict-predictor-v4 repeat 1 (MB-R3/home-strix/ai02-v1) |
| `ignored-existing-state` | 1 | plan-dashboard-waves-v2 repeat 1 (MB-R3/home-strix/ai02-v1) |
| `budget-noncompletion` | 1 | design-alethiometer-gear-mesh repeat 1 (MB-R3/home-strix-fullctx/ai02-fullctx-v1) |
| `wrong-domain-rule` | 1 | orchestrate-sl-sim-phase-one repeat 1 (MB-R3/home-strix-fullctx/ai02-fullctx-v1c) |

## Quality panel

4 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Home-lab Strix Halo box (Ryzen AI Max+ 395, 112 GiB GTT) over Tailscale; the bench drove an already-running server and never managed it. Weights/quant and drafter differ from the Mac MTPLX pack (see name), so this row is never pooled with Mac or cloud rows. Thinking on / reasoning medium as on the Mac split row; reasoning observed, effort level not characterised.
- Merged row: the capped windows used the Mac row's 192 KiB input-JSON admission cap; the tasks it blocked were rerun as a disclosed full-context supplement (byte cap removed, native 229,376-token guardrail, everything else frozen). The cap only gated admission and never changed a fitted run, so the supplement's runs fill those tasks here.
- 5 unscored physical attempt(s) (harness/environment), excluded from rates: design-alethiometer-gear-mesh (harness-cap: input-admission unavailable (192 KiB input-JSON); foal-meadow-regression-review-v2 (harness-cap: input-admission unavailable (192 KiB input-JSON); kirkland-compose-adoption (harness-cap: input-admission unavailable (192 KiB input-JSON); orchestrate-sl-sim-phase-one (harness-cap: input-admission unavailable (192 KiB input-JSON); vhs-room-registry-sync-v2 (harness-cap: input-admission unavailable (192 KiB input-JSON)
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
