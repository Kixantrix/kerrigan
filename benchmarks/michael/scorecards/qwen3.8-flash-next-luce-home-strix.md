# Qwen3.8-Flash-Next (home Strix, Lucebox UD-Q4_K_XL + MTP, T=0, split tools) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `qwen3.8-flash-next-luce-home-strix`
- **Deployment:** self-hosted infrastructure
- **Harness:** bench client (local adapter: Copilot CLI's tool set, own agent loop/prompting/history)
- **Conditions/epochs:** MB-R3/home-strix/ai01-luce-fn-v1
- **Overall:** 24/24 (86%–100%) across 24 tasks; pass@1 100%
- **Outcomes:** 24 pass, 0 model fail, 0 budget noncompletion, 2 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 24/24 tasks
- **Verified time:** median [IQR] 336s [244–481]
- **Tokens per run (in / out):** 339,150 / 19,830
- **Throughput per request (median [p10–p90]):** input 574 [105–982] tok/s, output 50 [42–65] tok/s; cached 97% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / 43.3 kJ per run (remote GPU package power, amdgpu hwmon at 1 Hz × request wall time; excludes the client Mac)
- **Use it for:** Implement × medium, Implement × small
- **Avoid it for:** no work type with ≥2 runs below 67%

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 1 | 1/1 (21%–100%) | 329s | 191,188 / 16,278 |
| Experiment × large | 1 | 1/1 (21%–100%) | 392s | 214,258 / 14,685 |
| Experiment × medium | 1 | 1/1 (21%–100%) | 501s | 289,418 / 25,338 |
| Experiment × small | 1 | 1/1 (21%–100%) | 196s | 77,951 / 7,781 |
| Implement × medium | 6 | 6/6 (61%–100%) | 524s | 542,602 / 31,022 |
| Implement × small | 3 | 3/3 (44%–100%) | 237s | 102,263 / 10,499 |
| Operate × large | 1 | 1/1 (21%–100%) | 1246s | 1,275,794 / 57,072 |
| Operate × small | 1 | 1/1 (21%–100%) | 81s | 37,519 / 3,035 |
| Orchestrate × large | 1 | 1/1 (21%–100%) | 727s | 973,345 / 33,003 |
| Orchestrate × medium | 1 | 1/1 (21%–100%) | 366s | 138,056 / 15,614 |
| Research × medium | 1 | 1/1 (21%–100%) | 229s | 135,898 / 10,145 |
| Research × small | 2 | 2/2 (34%–100%) | 200s | 88,764 / 8,770 |
| Review and repair × medium | 2 | 2/2 (34%–100%) | 419s | 253,344 / 17,942 |
| Understand and plan × small | 2 | 2/2 (34%–100%) | 287s | 279,779 / 10,957 |

## Failure patterns

None observed in scored runs.

## Quality panel

0 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Home-lab Strix Halo box (Ryzen AI Max+ 395, 112 GiB GTT) over Tailscale; the bench drove an already-running server and never managed it. Weights/quant and drafter differ from the Mac MTPLX pack (see name), so this row is never pooled with Mac or cloud rows. Thinking on / reasoning medium as on the Mac split row; reasoning observed, effort level not characterised.
- Admission: served-context guardrail (context − 16,384 output tokens); budgets otherwise match the Mac Inkling split row.
- Qwen3.8-Flash-Next on Lucebox (runtime comparison vs Halogen; ai-01): UD-Q4_K_XL GGUF (different quantisation from Halogen's checkpoint) + MTP drafter, 1 slot, context 131,072 auto-sized by Lucebox (input guardrail 114,688), temperature 0 sent explicitly (MTP engaged), Lucebox force-closes thinking at max_tokens - 8,192, 2,400 s per-request deadline. Served id 'luce' (row separated by condition).
- 2 unscored physical attempt(s) (harness/environment), excluded from rates: design-alethiometer-gear-mesh (does not fit: served-context input guardrail reached (131072); foal-meadow-regression-review-v3 (does not fit: served-context input guardrail reached (131072)
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
