# Qwen4-35B-A3B (user's Mac, Qwen-recommended sampling + cache-ram 2 GiB: UD-Q3_K_XL, ctx 262K, full 26) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `qwen4-35b-a3b-mac-q3kxl-262k-qrec-home-strix`
- **Deployment:** self-hosted infrastructure
- **Harness:** bench client (local adapter: Copilot CLI's tool set, own agent loop/prompting/history)
- **Conditions/epochs:** MB-R3/home-strix/mac-q3kxl-256k-qrec
- **Overall:** 21/25 (65%–94%) across 25 tasks; pass@1 84%
- **Outcomes:** 21 pass, 4 model fail, 0 budget noncompletion, 0 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 21/25 tasks
- **Verified time:** median [IQR] 250s [144–321]
- **Tokens per run (in / out):** 309,984 / 20,886
- **Throughput per request (median [p10–p90]):** input 1122 [239–1401] tok/s, output 83 [73–94] tok/s; cached 96% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** Implement × medium, Implement × small, Review and repair × medium
- **Avoid it for:** Design × medium, Understand and plan × small

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 2 | 1/2 (9%–91%) | 445s | 126,330 / 33,416 |
| Experiment × large | 1 | 1/1 (21%–100%) | 231s | 197,489 / 16,497 |
| Experiment × medium | 1 | 0/1 (0%–79%) | — | 219,384 / 15,411 |
| Experiment × small | 1 | 1/1 (21%–100%) | 250s | 182,861 / 20,118 |
| Implement × medium | 5 | 5/5 (57%–100%) | 261s | 260,701 / 19,208 |
| Implement × small | 3 | 3/3 (44%–100%) | 157s | 105,235 / 12,451 |
| Operate × large | 1 | 0/1 (0%–79%) | — | 1,655,504 / 63,348 |
| Operate × small | 1 | 1/1 (21%–100%) | 47s | 34,930 / 2,962 |
| Orchestrate × large | 1 | 1/1 (21%–100%) | 606s | 993,939 / 43,342 |
| Orchestrate × medium | 1 | 1/1 (21%–100%) | 286s | 182,622 / 21,081 |
| Research × medium | 1 | 1/1 (21%–100%) | 109s | 83,245 / 7,926 |
| Research × small | 2 | 2/2 (34%–100%) | 121s | 101,154 / 8,644 |
| Review and repair × medium | 3 | 3/3 (44%–100%) | 371s | 541,158 / 30,485 |
| Understand and plan × small | 2 | 1/2 (9%–91%) | 210s | 250,987 / 11,244 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `model-failure-unclassified` | 2 | vhs-room-registry-sync-v2 repeat 1 (MB-R3/home-strix/mac-q3kxl-256k-qrec) |
| `runaway-generation` | 1 | design-alethiometer-gear-mesh repeat 1 (MB-R3/home-strix/mac-q3kxl-256k-qrec) |
| `ignored-existing-state` | 1 | plan-dashboard-waves-v2 repeat 1 (MB-R3/home-strix/mac-q3kxl-256k-qrec) |

## Quality panel

4 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- User's Mac (Apple M5 Max, 64 GB unified memory, shared with the bench client; not isolated), llama.cpp 0570c97 built from source (Metal) driven through client v26 Mac-local mode (loopback only, never the MTPLX port; resources from the Mac memory_pressure/swap snapshot; energy unknown). Qwen4-35B-A3B (Apache-2.0, MoE ~3.8B active) + MTP draft n-max 3, one slot, T=0 explicit, reasoning_effort not sent (template rejects 'medium'; template default), frozen 8-task subset. The frozen Mac resource guard stops a window on critical pressure or on swap growth at 2 consecutive request boundaries (any size, even ~30 MB). Inkling 2 Mini comparison uses its earlier Mac split-row results (7 of 8 subset tasks; vhs harness-blocked) from earlier days/conditions: pass/fail at T=0 is comparable; wall time and memory are not.
- Qwen-recommended sampling RERUN (user-approved 2026-12-08, user AFK): Qwen model-card thinking-mode sampling (temperature 0.6, top_p 0.95, top_k 20, min_p 0, presence_penalty 1.5) instead of T=0 greedy, and llama-server --cache-ram 2048 (host prompt-cache cap); otherwise as the clean greedy rows (preflight: no other model server, bench VM stopped; q8_0 KV; engram table on CPU/mmap; 32,768 output cap, a 32K hit counts as runaway). Stochastic: one run per task, results vary run to run. Real-use memory: combined ~36-37 GB, phys_footprint 7-9 GB (vs 14-17 GB without the cache cap), pressure normal, no swap growth, min free 29-34%. The first launch (17:29:54Z) was refused with zero requests by a preflight false positive (wrapper args mentioned llama-server; fixed). Grading batched after the last window.
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
