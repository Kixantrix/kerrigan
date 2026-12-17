# Qwen4-35B-A3B (user's Mac, UD-Q2_K_XL, ctx 131K/262K gates + 8-task subset; co-resident Inkling) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `qwen4-35b-a3b-mac-q2kxl-coresident-home-strix`
- **Deployment:** self-hosted infrastructure
- **Harness:** bench client (local adapter: Copilot CLI's tool set, own agent loop/prompting/history)
- **Conditions/epochs:** MB-R3/home-strix/mac-q2kxl-131k-s8
- **Overall:** 5/6 (44%–97%) across 6 tasks; pass@1 83%
- **Outcomes:** 5 pass, 1 model fail, 0 budget noncompletion, 1 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 5/6 tasks
- **Verified time:** median [IQR] 95s [73–106]
- **Tokens per run (in / out):** 143,243 / 8,051
- **Throughput per request (median [p10–p90]):** input 1224 [275–1473] tok/s, output 95 [85–107] tok/s; cached 93% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** no work type with ≥3 runs at ≥90% yet
- **Avoid it for:** no work type with ≥2 runs below 67%

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Experiment × small | 1 | 1/1 (21%–100%) | 73s | 59,568 / 6,459 |
| Implement × small | 1 | 1/1 (21%–100%) | 109s | 89,016 / 10,176 |
| Research × medium | 1 | 1/1 (21%–100%) | 68s | 61,996 / 5,199 |
| Research × small | 1 | 1/1 (21%–100%) | 95s | 103,037 / 8,268 |
| Review and repair × medium | 1 | 1/1 (21%–100%) | 106s | 122,072 / 7,863 |
| Understand and plan × small | 1 | 0/1 (0%–79%) | — | 423,769 / 10,340 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `model-failure-unclassified` | 1 | plan-pa-wave2-ownership repeat 1 (MB-R3/home-strix/mac-q2kxl-131k-s8) |

## Quality panel

1 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- CO-RESIDENT Inkling, 20 GB: the native Inkling MTPLX server (~20 GB footprint) and the bench VM (Colima mbench, ~4.3 GB) were resident during these windows, so memory pressure, swap growth and guard stops partly reflect them, not Qwen4 alone. Superseded by the clean overnight runs (preflight: no other model server, bench VM stopped).
- User's Mac (Apple M5 Max, 64 GB unified memory, shared with the bench client; not isolated), llama.cpp 0570c97 built from source (Metal) driven through client v26 Mac-local mode (loopback only, never the MTPLX port; resources from the Mac memory_pressure/swap snapshot; energy unknown). Qwen4-35B-A3B (Apache-2.0, MoE ~3.8B active) + MTP draft n-max 3, one slot, T=0 explicit, reasoning_effort not sent (template rejects 'medium'; template default), frozen 8-task subset. The frozen Mac resource guard stops a window on critical pressure or on swap growth at 2 consecutive request boundaries (any size, even ~30 MB). Inkling 2 Mini comparison uses its earlier Mac split-row results (7 of 8 subset tasks; vhs harness-blocked) from earlier days/conditions: pass/fail at T=0 is comparable; wall time and memory are not.
- 1 unscored physical attempt(s) (harness/environment), excluded from rates: kirkland-compose-adoption (runtime:local_resource_pressure)
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
