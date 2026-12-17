# Qwen4-35B-A3B (user's Mac, CLEAN: llama.cpp Metal UD-Q4_K_XL, ctx 131K, q8_0 KV, engram on CPU/mmap, MTP, T=0, full 26) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `qwen4-35b-a3b-mac-q4kxl-131k-clean-home-strix`
- **Deployment:** self-hosted infrastructure
- **Harness:** bench client (local adapter: Copilot CLI's tool set, own agent loop/prompting/history)
- **Conditions/epochs:** MB-R3/home-strix/mac-q4kxl-128k-full
- **Overall:** 19/24 (60%–91%) across 24 tasks; pass@1 79%
- **Outcomes:** 19 pass, 5 model fail, 0 budget noncompletion, 2 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 19/24 tasks
- **Verified time:** median [IQR] 213s [126–292]
- **Tokens per run (in / out):** 232,178 / 20,848
- **Throughput per request (median [p10–p90]):** input 1071 [225–1354] tok/s, output 85 [77–99] tok/s; cached 96% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** Implement × medium, Implement × small
- **Avoid it for:** Design × medium, Research × small, Review and repair × medium, Understand and plan × small

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 2 | 1/2 (9%–91%) | 1085s | 408,683 / 59,007 |
| Experiment × large | 1 | 1/1 (21%–100%) | 338s | 670,840 / 25,082 |
| Experiment × medium | 1 | 1/1 (21%–100%) | 237s | 450,813 / 17,702 |
| Experiment × small | 1 | 1/1 (21%–100%) | 56s | 46,550 / 4,737 |
| Implement × medium | 6 | 6/6 (61%–100%) | 292s | 340,305 / 20,365 |
| Implement × small | 3 | 3/3 (44%–100%) | 213s | 178,930 / 14,520 |
| Operate × large | 1 | 0/1 (0%–79%) | — | 87,485 / 33,370 |
| Operate × small | 1 | 1/1 (21%–100%) | 55s | 43,119 / 3,341 |
| Orchestrate × medium | 1 | 1/1 (21%–100%) | 249s | 200,980 / 19,381 |
| Research × medium | 1 | 1/1 (21%–100%) | 69s | 71,314 / 4,948 |
| Research × small | 2 | 1/2 (9%–91%) | 81s | 69,424 / 5,407 |
| Review and repair × medium | 2 | 1/2 (9%–91%) | 132s | 84,656 / 21,180 |
| Understand and plan × small | 2 | 1/2 (9%–91%) | 143s | 148,510 / 27,424 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `runaway-generation` | 4 | design-alethiometer-gear-mesh repeat 1 (MB-R3/home-strix/mac-q4kxl-128k-full) |
| `model-failure-unclassified` | 1 | research-serverless-cost-v4 repeat 1 (MB-R3/home-strix/mac-q4kxl-128k-full) |

## Quality panel

5 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- User's Mac (Apple M5 Max, 64 GB unified memory, shared with the bench client; not isolated), llama.cpp 0570c97 built from source (Metal) driven through client v26 Mac-local mode (loopback only, never the MTPLX port; resources from the Mac memory_pressure/swap snapshot; energy unknown). Qwen4-35B-A3B (Apache-2.0, MoE ~3.8B active) + MTP draft n-max 3, one slot, T=0 explicit, reasoning_effort not sent (template rejects 'medium'; template default), frozen 8-task subset. The frozen Mac resource guard stops a window on critical pressure or on swap growth at 2 consecutive request boundaries (any size, even ~30 MB). Inkling 2 Mini comparison uses its earlier Mac split-row results (7 of 8 subset tasks; vhs harness-blocked) from earlier days/conditions: pass/fail at T=0 is comparable; wall time and memory are not.
- CLEAN Mac run (2026-12-07): preflight refused any other resident model server (Inkling MTPLX stopped and disabled by Local AI setup) and the bench VM was stopped during windows; q8_0 KV; the shard-2 n-gram engram table kept file-backed on CPU (-ot per_layer_token_embd.weight=CPU); 32,768 output cap (a 32K hit counts as runaway). Synthetic fit gates (MBR5-mac-qwen4-fit-gates.json) estimated ~34 GB, but real multi-turn use peaked at ~44 GB combined (phys_footprint 14-17 GB, likely llama.cpp host-side prompt caching) with pressure 'warning' and min free 20-22%; swap grew <=0.2 GB. T=0 greedy decoding is not the Qwen model-card sampling; most non-passes are 32K runaway loops, which may partly reflect greedy decoding on low-bit quants. Grading batched after the last Mac window.
- 2 unscored physical attempt(s) (harness/environment), excluded from rates: foal-meadow-regression-review-v3 (does not fit: served-context input guardrail reached (131072); orchestrate-sl-sim-phase-one (does not fit: served-context input guardrail reached (131072)
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
