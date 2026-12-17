# DeepSeek-V4.1-Flash-1214 (home Strix, TWO boxes, StrixFold TP2 over ONE USB4 cable, nixlab EXL3 2.91bpw @31507125 local lock, CONTEXT 256K / 4 streams, DSpark drafts, full 26) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `strixfold-dsv41-1214-home-strix`
- **Deployment:** self-hosted infrastructure
- **Harness:** bench client (local adapter: Copilot CLI's tool set, own agent loop/prompting/history)
- **Conditions/epochs:** MB-R3/home-strix/sf1214-256k-full
- **Overall:** 24/25 (80%–99%) across 25 tasks; pass@1 96%
- **Outcomes:** 24 pass, 1 model fail, 0 budget noncompletion, 1 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 24/25 tasks
- **Verified time:** median [IQR] 580s [394–864]
- **Tokens per run (in / out):** 427,791 / 29,923
- **Throughput per request (median [p10–p90]):** input n/a tok/s, output n/a tok/s; cached 86% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / 63.6 kJ per run (remote GPU package power, amdgpu hwmon at 1 Hz × request wall time; excludes the client Mac)
- **Use it for:** Implement × medium, Implement × small, Review and repair × medium
- **Avoid it for:** Design × medium

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 2 | 1/2 (9%–91%) | 499s | 63,478 / 27,912 |
| Experiment × large | 1 | 1/1 (21%–100%) | 717s | 542,151 / 37,938 |
| Experiment × medium | 1 | 1/1 (21%–100%) | 552s | 373,687 / 27,369 |
| Experiment × small | 1 | 1/1 (21%–100%) | 395s | 131,672 / 16,778 |
| Implement × medium | 6 | 6/6 (61%–100%) | 750s | 525,220 / 35,338 |
| Implement × small | 3 | 3/3 (44%–100%) | 587s | 189,132 / 23,102 |
| Operate × large | 1 | 1/1 (21%–100%) | 1355s | 1,299,830 / 66,675 |
| Operate × small | 1 | 1/1 (21%–100%) | 74s | 30,975 / 3,034 |
| Orchestrate × large | 1 | 1/1 (21%–100%) | 1634s | 1,323,922 / 70,070 |
| Orchestrate × medium | 1 | 1/1 (21%–100%) | 574s | 239,336 / 24,907 |
| Research × medium | 1 | 1/1 (21%–100%) | 342s | 71,696 / 13,154 |
| Research × small | 1 | 1/1 (21%–100%) | 148s | 63,810 / 6,588 |
| Review and repair × medium | 3 | 3/3 (44%–100%) | 982s | 672,569 / 36,013 |
| Understand and plan × small | 2 | 2/2 (34%–100%) | 472s | 377,159 / 18,185 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `runaway-generation` | 1 | design-alethiometer-gear-mesh repeat 1 (MB-R3/home-strix/sf1214-256k-full) |

## Quality panel

1 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Home-lab Strix Halo box (Ryzen AI Max+ 395, 112 GiB GTT) over Tailscale; the bench drove an already-running server and never managed it. Weights/quant and drafter differ from the Mac MTPLX pack (see name), so this row is never pooled with Mac or cloud rows. Thinking on / reasoning medium as on the Mac split row; reasoning observed, effort level not characterised.
- Admission: served-context guardrail (context − 16,384 output tokens); budgets otherwise match the Mac Inkling split row.
- StrixFold TP2 (Shoestring-dev/StrixFold 12e6aaa + a LOCAL lock commit 976e601) serving DeepSeek-V4.1-Flash-1214 across ai-01 (rank 1) and ai-02 (rank 0, API) over ONE USB4 cable (40 Gb/s, MTU 1500; StrixFold documents -6-7% decode / -14-16% prompt reading vs two cables). Pack: nixlab EXL3 2.91 bpw @31507125, NOT StrixFold-verified: nixlab replaced the pinned 307f7d7c with a re-quantized pack (w2 3-bit all layers, w1/w3 2-bit L18-24, shared experts 5-bit; same K2 widths, different mix); the local lock pins its Hub manifest, 192,499 tensors and K2 histogram, and every file was authenticated against it (block MB-SF1214, ruling B). Engram: deepseek-ai 1214 @1589ebaa. Userspace: StrixFold's rootless Podman image (ROCm 10.1.0 / HIP 7.16; upstream numbers use 10.0.0-4) on the stock Ubuntu kernel 7.0.0-44, GTT raised to 124 GiB. CONTEXT 262,144 shared by STREAMS=4 (inputs prepared at R=1,048,576), DRAFTS=1, THINKING=1, L2_PREFETCH=1, prompt cache 8 GiB RAM + 128 GiB disk. Sampling: DeepSeek's T 1.0 / top_p 1.0 plus top_k 56 (StrixFold refuses sampling without top_k; 56 is its maximum); unseeded requests are keyed to their prompt. History is the frozen default (reasoning resent; the pinned DeepSeek chat template decides what it renders). Gates passed first: ~240K retrieval 8/8 with GTT flat at 104.1 GiB per box, greedy and seeded repeats identical, tool call + code answer correct. Two non-passes: research-serverless-cost-v4 stopped at once on parallel tool calls (local_parallel_tools_denied, a frozen client rule); design-alethiometer-gear-mesh hit the 32,768-token output cap (runaway). Energy: ai-02 (rank 0) only; ai-01's draw is unmeasured. Stochastic, one run per task.
- 1 unscored physical attempt(s) (harness/environment), excluded from rates: research-serverless-cost-v4 (runtime:local_parallel_tools_denied)
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
