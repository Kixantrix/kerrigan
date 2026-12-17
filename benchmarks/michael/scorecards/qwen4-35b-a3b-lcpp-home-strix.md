# Qwen4-35B-A3B (home Strix, llama.cpp Vulkan UD-Q4_K_XL, ctx 65K, T=0, 8-task subset, split tools) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `qwen4-35b-a3b-lcpp-home-strix`
- **Deployment:** self-hosted infrastructure
- **Harness:** bench client (local adapter: Copilot CLI's tool set, own agent loop/prompting/history)
- **Conditions/epochs:** MB-R3/home-strix/ai02-qwen4-lcpp-c
- **Overall:** 5/6 (44%–97%) across 6 tasks; pass@1 83%
- **Outcomes:** 5 pass, 1 model fail, 0 budget noncompletion, 2 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 5/6 tasks
- **Verified time:** median [IQR] 259s [124–286]
- **Tokens per run (in / out):** 168,529 / 11,742
- **Throughput per request (median [p10–p90]):** input 822 [203–1016] tok/s, output 46 [44–48] tok/s; cached 94% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / 23.7 kJ per run (remote GPU package power, amdgpu hwmon at 1 Hz × request wall time; excludes the client Mac)
- **Use it for:** no work type with ≥3 runs at ≥90% yet
- **Avoid it for:** no work type with ≥2 runs below 67%

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Experiment × small | 1 | 1/1 (21%–100%) | 536s | 157,937 / 23,857 |
| Implement × small | 1 | 1/1 (21%–100%) | 259s | 87,475 / 11,543 |
| Research × medium | 1 | 1/1 (21%–100%) | 117s | 87,408 / 4,715 |
| Research × small | 1 | 1/1 (21%–100%) | 124s | 74,395 / 5,078 |
| Review and repair × medium | 1 | 1/1 (21%–100%) | 286s | 162,944 / 12,033 |
| Understand and plan × small | 1 | 0/1 (0%–79%) | — | 441,017 / 13,228 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `model-failure-unclassified` | 1 | plan-pa-wave2-ownership repeat 1 (MB-R3/home-strix/ai02-qwen4-lcpp-c) |

## Quality panel

1 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Home-lab Strix Halo box (Ryzen AI Max+ 395, 112 GiB GTT) over Tailscale; the bench drove an already-running server and never managed it. Weights/quant and drafter differ from the Mac MTPLX pack (see name), so this row is never pooled with Mac or cloud rows. Thinking on / reasoning medium as on the Mac split row; reasoning observed, effort level not characterised.
- Admission: served-context guardrail (context − 16,384 output tokens); budgets otherwise match the Mac Inkling split row.
- Qwen4-35B-A3B (released 2026-12-04, Apache-2.0; MoE 256 experts / ~3.8B active, hybrid GatedDeltaNet + sparse attention, 1M native context) unsloth UD-Q4_K_XL GGUF on llama.cpp server-vulkan (b12977), ai-02, ONE slot at a served context of 65,536 (input guardrail 49,152), no MTP, T=0 explicit; frozen 8-task subset only (llama.cpp baseline for quality vs Flash-Next; infra moved the AI boxes to vLLM next). reasoning_effort NOT sent: the Qwen4 template rejects 'medium' (low/high/xhigh only), so the template default applies (user: thinking at model default); llama.cpp does not report reasoning tokens. Two earlier attempts scored nothing and are disclosed: -a (served id was the GGUF path; zero requests), -b (HTTP 400 on reasoning_effort). Operator FP8 download overlapped 18:28:42Z to before 19:00Z (network/disk only, MemAvailable 89-95 GiB).
- 2 unscored physical attempt(s) (harness/environment), excluded from rates: kirkland-compose-adoption (does not fit: served-context input guardrail reached (65536 ); vhs-room-registry-sync-v2 (does not fit: served-context input guardrail reached (65536 )
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
