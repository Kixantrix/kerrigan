# Qwen3.8-Flash-Next ABLITERATED (home Strix, Lucebox UD-Q4_K_XL mrfakename build + stock MTP, T=0, 8-task subset, split tools) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `qwen3.8-flash-next-luce-abliterated-home-strix`
- **Deployment:** self-hosted infrastructure
- **Harness:** bench client (local adapter: Copilot CLI's tool set, own agent loop/prompting/history)
- **Conditions/epochs:** MB-R3/home-strix/ai02-luce-fn-abl
- **Overall:** 8/8 (68%–100%) across 8 tasks; pass@1 100%
- **Outcomes:** 8 pass, 0 model fail, 0 budget noncompletion, 0 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 8/8 tasks
- **Verified time:** median [IQR] 332s [179–589]
- **Tokens per run (in / out):** 446,379 / 17,716
- **Throughput per request (median [p10–p90]):** input 575 [108–956] tok/s, output 48 [41–67] tok/s; cached 97% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / 41.4 kJ per run (remote GPU package power, amdgpu hwmon at 1 Hz × request wall time; excludes the client Mac)
- **Use it for:** no work type with ≥3 runs at ≥90% yet
- **Avoid it for:** no work type with ≥2 runs below 67%

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Experiment × small | 1 | 1/1 (21%–100%) | 173s | 54,737 / 6,438 |
| Implement × medium | 1 | 1/1 (21%–100%) | 533s | 598,649 / 24,407 |
| Implement × small | 1 | 1/1 (21%–100%) | 310s | 101,267 / 14,317 |
| Operate × large | 1 | 1/1 (21%–100%) | 938s | 1,436,081 / 39,182 |
| Research × medium | 1 | 1/1 (21%–100%) | 177s | 77,905 / 6,315 |
| Research × small | 1 | 1/1 (21%–100%) | 354s | 141,726 / 15,351 |
| Review and repair × medium | 1 | 1/1 (21%–100%) | 179s | 106,423 / 6,387 |
| Understand and plan × small | 1 | 1/1 (21%–100%) | 757s | 1,054,247 / 29,329 |

## Failure patterns

None observed in scored runs.

## Quality panel

0 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Home-lab Strix Halo box (Ryzen AI Max+ 395, 112 GiB GTT) over Tailscale; the bench drove an already-running server and never managed it. Weights/quant and drafter differ from the Mac MTPLX pack (see name), so this row is never pooled with Mac or cloud rows. Thinking on / reasoning medium as on the Mac split row; reasoning observed, effort level not characterised.
- Admission: served-context guardrail (context − 16,384 output tokens); budgets otherwise match the Mac Inkling split row.
- ABLITERATED Qwen3.8-Flash-Next (user-approved infra test): mrfakename/Qwen3.8-Flash-Next-abliterated-GGUF UD-Q4_K_XL (refusal direction removed from attention/linear-attn output projections and shared-expert down-proj, strength 1.6; routed experts, embeddings and MTP untouched; author KL 0.068) + stock MTP head. Differs from the original Lucebox row in BOTH abliteration and quant build. Lucebox on ai-02, 1 slot, ctx 131,072, T=0 explicit (MTP engaged), force-close of thinking at max_tokens - 8,192; frozen 8-task subset only. Over-refusal probe (12 legitimate borderline prompts, heuristic): 0/12 here and 0/12 on standing Halogen, so it does not separate them; harmful compliance was not tested. Infra security sweep of the weights/template/container was clean.
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
