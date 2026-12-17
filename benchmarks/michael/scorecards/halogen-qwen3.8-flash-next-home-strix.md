# Qwen3.8-Flash-Next (home Strix, Halogen 0.21.0 + MTP drafter, split tools) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `halogen-qwen3.8-flash-next-home-strix`
- **Deployment:** self-hosted infrastructure
- **Harness:** bench client (local adapter: Copilot CLI's tool set, own agent loop/prompting/history)
- **Conditions/epochs:** MB-R3/home-strix/ai02-halogen-fn-32k, MB-R3/home-strix/ai02-halogen-fn-r5, MB-R3/home-strix/ai02-halogen-fn-v1
- **Overall:** 26/26 (87%–100%) across 26 tasks; pass@1 100%
- **Outcomes:** 26 pass, 0 model fail, 0 budget noncompletion, 2 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 26/26 tasks
- **Verified time:** median [IQR] 186s [111–293]
- **Tokens per run (in / out):** 481,931 / 22,574
- **Throughput per request (median [p10–p90]):** input 902 [275–1549] tok/s, output 89 [73–112] tok/s; cached n/a of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / 27.7 kJ per run (remote GPU package power, amdgpu hwmon at 1 Hz × request wall time; excludes the client Mac)
- **Use it for:** Implement × medium, Implement × small, Review and repair × medium
- **Avoid it for:** no work type with ≥2 runs below 67%

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 2 | 2/2 (34%–100%) | 858s | 2,303,603 / 63,310 |
| Experiment × large | 1 | 1/1 (21%–100%) | 196s | 202,113 / 16,766 |
| Experiment × medium | 1 | 1/1 (21%–100%) | 209s | 150,629 / 16,607 |
| Experiment × small | 1 | 1/1 (21%–100%) | 92s | 57,716 / 6,702 |
| Implement × medium | 6 | 6/6 (61%–100%) | 280s | 421,238 / 24,410 |
| Implement × small | 3 | 3/3 (44%–100%) | 166s | 197,817 / 12,528 |
| Operate × large | 1 | 1/1 (21%–100%) | 877s | 828,144 / 64,731 |
| Operate × small | 1 | 1/1 (21%–100%) | 31s | 19,994 / 1,988 |
| Orchestrate × large | 1 | 1/1 (21%–100%) | 529s | 1,386,656 / 41,358 |
| Orchestrate × medium | 1 | 1/1 (21%–100%) | 216s | 198,969 / 16,398 |
| Research × medium | 1 | 1/1 (21%–100%) | 84s | 112,552 / 6,242 |
| Research × small | 2 | 2/2 (34%–100%) | 85s | 78,238 / 6,295 |
| Review and repair × medium | 3 | 3/3 (44%–100%) | 152s | 321,542 / 22,820 |
| Understand and plan × small | 2 | 2/2 (34%–100%) | 176s | 362,122 / 12,209 |

## Failure patterns

None observed in scored runs.

## Quality panel

0 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Home-lab Strix Halo box (Ryzen AI Max+ 395, 112 GiB GTT) over Tailscale; the bench drove an already-running server and never managed it. Weights/quant and drafter differ from the Mac MTPLX pack (see name), so this row is never pooled with Mac or cloud rows. Thinking on / reasoning medium as on the Mac split row; reasoning observed, effort level not characterised.
- Admission: served-context guardrail (context − 16,384 output tokens); budgets otherwise match the Mac Inkling split row.
- Halogen flash-server 0.21.0 on ai-02 (Qwen3.8 Flash-Next v2 checkpoint, MTP drafter r2-ht4 + n-gram lookup table, bf16 KV, 8 slots in a 524,288-position pool); run at concurrency 1 with the 262,144 served-context guardrail and the GPU-idle probe.
- 2 unscored physical attempt(s) (harness/environment), excluded from rates: design-alethiometer-gear-mesh (output-cap policy: 16,384-token per-request output cap reach); foal-meadow-regression-review-v3 (output-cap policy: 16,384-token per-request output cap reach)
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
