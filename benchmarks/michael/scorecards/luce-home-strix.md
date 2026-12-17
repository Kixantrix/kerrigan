# Inkling-2-mini (home Strix, Lucebox IQ4_NL+DSpark, split tools) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `luce-home-strix`
- **Deployment:** self-hosted infrastructure
- **Harness:** bench client (local adapter: Copilot CLI's tool set, own agent loop/prompting/history)
- **Conditions/epochs:** MB-R3/home-strix/ai01-v2, MB-R3/home-strix/ai01-v2b, MB-R3/home-strix/ai01-v2c
- **Overall:** 20/22 (72%–97%) across 22 tasks; pass@1 91%
- **Outcomes:** 20 pass, 1 model fail, 1 budget noncompletion, 1 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 20/22 tasks
- **Verified time:** median [IQR] 470s [262–1077]
- **Tokens per run (in / out):** 1,055,603 / 32,967
- **Throughput per request (median [p10–p90]):** input 416 [174–696] tok/s, output 56 [32–89] tok/s; cached 98% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / 86.8 kJ per run (remote GPU package power, amdgpu hwmon at 1 Hz × request wall time; excludes the client Mac)
- **Use it for:** Implement × medium, Implement × small, Review and repair × medium
- **Avoid it for:** Design × medium, Understand and plan × small

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 2 | 1/2 (9%–91%) | 341s | 1,949,620 / 66,898 |
| Experiment × large | 1 | 1/1 (21%–100%) | 514s | 601,537 / 22,462 |
| Experiment × medium | 1 | 1/1 (21%–100%) | 432s | 456,305 / 16,263 |
| Experiment × small | 1 | 1/1 (21%–100%) | 203s | 136,577 / 8,866 |
| Implement × medium | 4 | 4/4 (51%–100%) | 708s | 744,685 / 31,323 |
| Implement × small | 3 | 3/3 (44%–100%) | 272s | 219,446 / 13,725 |
| Operate × large | 1 | 1/1 (21%–100%) | 3495s | 4,582,013 / 120,510 |
| Operate × small | 1 | 1/1 (21%–100%) | 79s | 54,791 / 2,585 |
| Orchestrate × large | 1 | 1/1 (21%–100%) | 1709s | 3,227,789 / 58,391 |
| Research × medium | 1 | 1/1 (21%–100%) | 173s | 101,917 / 6,844 |
| Research × small | 1 | 1/1 (21%–100%) | 234s | 231,222 / 8,205 |
| Review and repair × medium | 3 | 3/3 (44%–100%) | 1437s | 1,716,303 / 49,045 |
| Understand and plan × small | 2 | 1/2 (9%–91%) | 509s | 572,944 / 16,874 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `budget-noncompletion` | 1 | design-alethiometer-gear-mesh repeat 1 (MB-R3/home-strix/ai01-v2) |
| `ignored-existing-state` | 1 | plan-dashboard-waves-v2 repeat 1 (MB-R3/home-strix/ai01-v2) |

## Quality panel

2 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Home-lab Strix Halo box (Ryzen AI Max+ 395, 112 GiB GTT) over Tailscale; the bench drove an already-running server and never managed it. Weights/quant and drafter differ from the Mac MTPLX pack (see name), so this row is never pooled with Mac or cloud rows. Thinking on / reasoning medium as on the Mac split row; reasoning observed, effort level not characterised.
- Admission: served-context guardrail (context − 16,384 output tokens); budgets otherwise match the Mac Inkling split row.
- Lucebox v2 (persistent 1 Hz power sampler) ran as v2 + disclosed continuations: v2b (7 tasks left unrun by a 1 h budget stop; graded under an approved release supplement citing the server journal after a /props timeout during a long decode) and v2c (vhs-v2 rerun with the GPU-idle probe). Lucebox Inkling is single-stream (max concurrency 1: no paged decode path).
- 1 unscored physical attempt(s) (harness/environment), excluded from rates: vhs-room-registry-sync-v2 (remote-observation-failed:<urlopen error timed out>)
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
