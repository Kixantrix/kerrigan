# Inkling-2-mini (home Strix, Lucebox IQ4_NL+DSpark, split tools, full context: capped-task supplement) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, research-cs-speech-stack, research-serverless-cost-v2, review-conflict-predictor-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `luce-home-strix-fullctx`
- **Deployment:** self-hosted infrastructure
- **Conditions/epochs:** MB-R3/home-strix-fullctx/ai01-fullctx-v1, MB-R3/home-strix-fullctx/ai01-fullctx-v1b, MB-R3/home-strix-fullctx/ai01-fullctx-v1c, MB-R3/home-strix-fullctx/ai01-fullctx-v1d, MB-R3/home-strix-fullctx/ai01-fullctx-v1e
- **Overall:** 3/4 (30%–95%) across 4 tasks; pass@1 75%
- **Outcomes:** 3 pass, 0 model fail, 1 budget noncompletion, 1 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 3/4 tasks
- **Verified time:** median [IQR] 2388s [1850–2592]
- **Tokens per run (in / out):** 3,204,620 / 85,156
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / 235.0 kJ per run (remote GPU package power, amdgpu hwmon at 1 Hz × request wall time; excludes the client Mac)
- **Use it for:** no work type with ≥3 runs at ≥90% yet
- **Avoid it for:** no work type with ≥2 runs below 67%

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 1 | 0/1 (0%–79%) | — | 3,490,668 / 118,177 |
| Implement × medium | 1 | 1/1 (21%–100%) | 1312s | 1,588,674 / 51,463 |
| Operate × large | 1 | 1/1 (21%–100%) | 2795s | 4,358,468 / 94,134 |
| Orchestrate × large | 1 | 1/1 (21%–100%) | 2388s | 3,380,672 / 76,848 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `budget-noncompletion` | 1 | design-alethiometer-gear-mesh repeat 1 (MB-R3/home-strix-fullctx/ai01-fullctx-v1b) |

## Quality panel

1 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Home-lab Strix Halo box (Ryzen AI Max+ 395, 112 GiB GTT) over Tailscale; the bench drove an already-running server and never managed it. Weights/quant and drafter differ from the Mac MTPLX pack (see name), so this row is never pooled with Mac or cloud rows. Thinking on / reasoning medium as on the Mac split row; reasoning observed, effort level not characterised.
- Disclosed supplement, never merged into the capped row: only the tasks that hit the 192 KiB input cap, rerun with the byte cap removed and the native 229,376-token guardrail (reaching it is a budget noncompletion). Everything else frozen.
- 1 unscored physical attempt(s) (harness/environment), excluded from rates: review-conflict-predictor-v4 (runtime:The operation was aborted due to timeout)
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
