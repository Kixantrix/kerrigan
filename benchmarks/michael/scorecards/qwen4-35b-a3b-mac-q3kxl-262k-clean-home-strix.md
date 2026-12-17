# Qwen4-35B-A3B (user's Mac, CLEAN: llama.cpp Metal UD-Q3_K_XL, ctx 262K, q8_0 KV, engram on CPU/mmap, MTP, T=0, full 26) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `qwen4-35b-a3b-mac-q3kxl-262k-clean-home-strix`
- **Deployment:** self-hosted infrastructure
- **Harness:** bench client (local adapter: Copilot CLI's tool set, own agent loop/prompting/history)
- **Conditions/epochs:** MB-R3/home-strix/mac-q3kxl-256k-full
- **Overall:** 16/26 (43%–78%) across 26 tasks; pass@1 62%
- **Outcomes:** 16 pass, 10 model fail, 0 budget noncompletion, 0 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 16/26 tasks
- **Verified time:** median [IQR] 242s [126–309]
- **Tokens per run (in / out):** 206,550 / 23,754
- **Throughput per request (median [p10–p90]):** input 1122 [238–1439] tok/s, output 87 [79–99] tok/s; cached 95% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** Implement × small
- **Avoid it for:** Design × medium, Research × small, Review and repair × medium, Understand and plan × small

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 2 | 0/2 (0%–66%) | — | 35,339 / 33,133 |
| Experiment × large | 1 | 1/1 (21%–100%) | 276s | 400,171 / 20,698 |
| Experiment × medium | 1 | 1/1 (21%–100%) | 133s | 90,879 / 10,215 |
| Experiment × small | 1 | 1/1 (21%–100%) | 231s | 180,254 / 19,833 |
| Implement × medium | 6 | 5/6 (44%–97%) | 311s | 437,860 / 26,865 |
| Implement × small | 3 | 3/3 (44%–100%) | 159s | 112,407 / 14,232 |
| Operate × large | 1 | 0/1 (0%–79%) | — | 77,682 / 33,405 |
| Operate × small | 1 | 1/1 (21%–100%) | 74s | 56,452 / 5,477 |
| Orchestrate × large | 1 | 0/1 (0%–79%) | — | 306,236 / 34,777 |
| Orchestrate × medium | 1 | 1/1 (21%–100%) | 643s | 414,377 / 51,100 |
| Research × medium | 1 | 1/1 (21%–100%) | 80s | 91,770 / 6,263 |
| Research × small | 2 | 1/2 (9%–91%) | 152s | 84,773 / 8,382 |
| Review and repair × medium | 3 | 1/3 (6%–79%) | 308s | 140,503 / 27,493 |
| Understand and plan × small | 2 | 0/2 (0%–66%) | — | 63,186 / 33,213 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `runaway-generation` | 8 | design-alethiometer-case-v4 repeat 1 (MB-R3/home-strix/mac-q3kxl-256k-full) |
| `model-failure-unclassified` | 2 | research-serverless-cost-v4 repeat 1 (MB-R3/home-strix/mac-q3kxl-256k-full) |

## Quality panel

10 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- User's Mac (Apple M5 Max, 64 GB unified memory, shared with the bench client; not isolated), llama.cpp 0570c97 built from source (Metal) driven through client v26 Mac-local mode (loopback only, never the MTPLX port; resources from the Mac memory_pressure/swap snapshot; energy unknown). Qwen4-35B-A3B (Apache-2.0, MoE ~3.8B active) + MTP draft n-max 3, one slot, T=0 explicit, reasoning_effort not sent (template rejects 'medium'; template default), frozen 8-task subset. The frozen Mac resource guard stops a window on critical pressure or on swap growth at 2 consecutive request boundaries (any size, even ~30 MB). Inkling 2 Mini comparison uses its earlier Mac split-row results (7 of 8 subset tasks; vhs harness-blocked) from earlier days/conditions: pass/fail at T=0 is comparable; wall time and memory are not.
- CLEAN Mac run (2026-12-07): preflight refused any other resident model server (Inkling MTPLX stopped and disabled by Local AI setup) and the bench VM was stopped during windows; q8_0 KV; the shard-2 n-gram engram table kept file-backed on CPU (-ot per_layer_token_embd.weight=CPU); 32,768 output cap (a 32K hit counts as runaway). Synthetic fit gates (MBR5-mac-qwen4-fit-gates.json) estimated ~34 GB, but real multi-turn use peaked at ~44 GB combined (phys_footprint 14-17 GB, likely llama.cpp host-side prompt caching) with pressure 'warning' and min free 20-22%; swap grew <=0.2 GB. T=0 greedy decoding is not the Qwen model-card sampling; most non-passes are 32K runaway loops, which may partly reflect greedy decoding on low-bit quants. Grading batched after the last Mac window.
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
