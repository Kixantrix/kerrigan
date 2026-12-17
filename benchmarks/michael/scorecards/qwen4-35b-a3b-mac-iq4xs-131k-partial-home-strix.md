# Qwen4-35B-A3B (user's Mac, CLEAN: UD-IQ4_XS, ctx 131K; partial, stopped by scope change) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `qwen4-35b-a3b-mac-iq4xs-131k-partial-home-strix`
- **Deployment:** self-hosted infrastructure
- **Harness:** bench client (local adapter: Copilot CLI's tool set, own agent loop/prompting/history)
- **Conditions/epochs:** MB-R3/home-strix/mac-iq4xs-128k-full
- **Overall:** 4/5 (38%–96%) across 5 tasks; pass@1 80%
- **Outcomes:** 4 pass, 1 model fail, 0 budget noncompletion, 1 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 4/5 tasks
- **Verified time:** median [IQR] 121s [81–173]
- **Tokens per run (in / out):** 122,161 / 11,028
- **Throughput per request (median [p10–p90]):** input 982 [241–1409] tok/s, output 91 [82–108] tok/s; cached 94% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** no work type with ≥3 runs at ≥90% yet
- **Avoid it for:** no work type with ≥2 runs below 67%

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Experiment × small | 1 | 1/1 (21%–100%) | 87s | 75,358 / 7,995 |
| Implement × small | 2 | 2/2 (34%–100%) | 191s | 163,482 / 15,218 |
| Operate × small | 1 | 1/1 (21%–100%) | 60s | 91,641 / 4,086 |
| Understand and plan × small | 1 | 0/1 (0%–79%) | — | 116,843 / 12,626 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `ignored-existing-state` | 1 | plan-dashboard-waves-v2 repeat 1 (MB-R3/home-strix/mac-iq4xs-128k-full) |

## Quality panel

1 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- User's Mac (Apple M5 Max, 64 GB unified memory, shared with the bench client; not isolated), llama.cpp 0570c97 built from source (Metal) driven through client v26 Mac-local mode (loopback only, never the MTPLX port; resources from the Mac memory_pressure/swap snapshot; energy unknown). Qwen4-35B-A3B (Apache-2.0, MoE ~3.8B active) + MTP draft n-max 3, one slot, T=0 explicit, reasoning_effort not sent (template rejects 'medium'; template default), frozen 8-task subset. The frozen Mac resource guard stops a window on critical pressure or on swap growth at 2 consecutive request boundaries (any size, even ~30 MB). Inkling 2 Mini comparison uses its earlier Mac split-row results (7 of 8 subset tasks; vhs harness-blocked) from earlier days/conditions: pass/fail at T=0 is comparable; wall time and memory are not.
- CLEAN Mac run (2026-12-07): preflight refused any other resident model server (Inkling MTPLX stopped and disabled by Local AI setup) and the bench VM was stopped during windows; q8_0 KV; the shard-2 n-gram engram table kept file-backed on CPU (-ot per_layer_token_embd.weight=CPU); 32,768 output cap (a 32K hit counts as runaway). Synthetic fit gates (MBR5-mac-qwen4-fit-gates.json) estimated ~34 GB, but real multi-turn use peaked at ~44 GB combined (phys_footprint 14-17 GB, likely llama.cpp host-side prompt caching) with pressure 'warning' and min free 20-22%; swap grew <=0.2 GB. T=0 greedy decoding is not the Qwen model-card sampling; most non-passes are 32K runaway loops, which may partly reflect greedy decoding on low-bit quants. Grading batched after the last Mac window.
- Partial: the overnight chain started this full-26 row before the user narrowed the scope to Q4_K_XL @131K and Q3_K_XL @262K; stopped via stop.json after 6 tasks (the cut task is unscored).
- 1 unscored physical attempt(s) (harness/environment), excluded from rates: grouping (external-stop-file)
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
