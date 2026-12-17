# Qwen4-35B-A3B (user's Mac, MTPLX 3.0.0 Bare-Speed pack, native MTP depth 3, ctx 262K, SSD session cache, Qwen-recommended sampling, full 26) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `qwen4-35b-a3b-mac-mtplx300-bare-speed-home-strix`
- **Deployment:** self-hosted infrastructure
- **Harness:** bench client (local adapter: Copilot CLI's tool set, own agent loop/prompting/history)
- **Conditions/epochs:** MB-R3/home-strix/mac-mtplx300-qwen4-full
- **Overall:** 21/26 (62%–91%) across 26 tasks; pass@1 81%
- **Outcomes:** 21 pass, 5 model fail, 0 budget noncompletion, 0 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 21/26 tasks
- **Verified time:** median [IQR] 102s [85–213]
- **Tokens per run (in / out):** 393,915 / 18,434
- **Throughput per request (median [p10–p90]):** input 2008 [318–3540] tok/s, output 163 [121–197] tok/s; cached 96% of prompt tokens; TTFT 0.33s (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** Implement × medium, Implement × small, Review and repair × medium
- **Avoid it for:** Design × medium, Research × small, Understand and plan × small

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 2 | 0/2 (0%–66%) | — | 149,250 / 20,942 |
| Experiment × large | 1 | 1/1 (21%–100%) | 200s | 661,199 / 22,787 |
| Experiment × medium | 1 | 1/1 (21%–100%) | 93s | 127,479 / 11,241 |
| Experiment × small | 1 | 1/1 (21%–100%) | 60s | 89,820 / 7,347 |
| Implement × medium | 6 | 6/6 (61%–100%) | 202s | 402,220 / 21,094 |
| Implement × small | 3 | 3/3 (44%–100%) | 94s | 141,837 / 9,726 |
| Operate × large | 1 | 1/1 (21%–100%) | 564s | 1,785,753 / 64,253 |
| Operate × small | 1 | 1/1 (21%–100%) | 22s | 33,639 / 1,737 |
| Orchestrate × large | 1 | 1/1 (21%–100%) | 545s | 1,889,318 / 64,038 |
| Orchestrate × medium | 1 | 1/1 (21%–100%) | 87s | 150,500 / 9,247 |
| Research × medium | 1 | 1/1 (21%–100%) | 48s | 69,660 / 4,777 |
| Research × small | 2 | 1/2 (9%–91%) | 60s | 65,608 / 6,186 |
| Review and repair × medium | 3 | 3/3 (44%–100%) | 184s | 510,783 / 21,009 |
| Understand and plan × small | 2 | 0/2 (0%–66%) | — | 316,766 / 10,418 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `model-failure-unclassified` | 3 | design-alethiometer-case-v4 repeat 1 (MB-R3/home-strix/mac-mtplx300-qwen4-full) |
| `wrong-domain-rule` | 1 | design-alethiometer-gear-mesh repeat 1 (MB-R3/home-strix/mac-mtplx300-qwen4-full) |
| `premature-stop-without-edit` | 1 | design-alethiometer-gear-mesh repeat 1 (MB-R3/home-strix/mac-mtplx300-qwen4-full) |
| `ignored-existing-state` | 1 | plan-dashboard-waves-v2 repeat 1 (MB-R3/home-strix/mac-mtplx300-qwen4-full) |

## Quality panel

5 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- User's Mac (Apple M5 Max, 64 GB unified memory, shared with the bench client; not isolated), llama.cpp 0570c97 built from source (Metal) driven through client v26 Mac-local mode (loopback only, never the MTPLX port; resources from the Mac memory_pressure/swap snapshot; energy unknown). Qwen4-35B-A3B (Apache-2.0, MoE ~3.8B active) + MTP draft n-max 3, one slot, T=0 explicit, reasoning_effort not sent (template rejects 'medium'; template default), frozen 8-task subset. The frozen Mac resource guard stops a window on critical pressure or on swap growth at 2 consecutive request boundaries (any size, even ~30 MB). Inkling 2 Mini comparison uses its earlier Mac split-row results (7 of 8 subset tasks; vhs harness-blocked) from earlier days/conditions: pass/fail at T=0 is comparable; wall time and memory are not.
- MTPLX 3.0.0 on the user's Mac (user-chosen test, handed over after Local AI setup's launcher was blocked twice by its own startup checks). Pack Youssofal/Qwen4-35B-A3B-MTPLX-Bare-Speed rev 9d7fca1a (~35.7 GB, n-gram/PLE table streamed from SSD), launched with the exact argv/env of 'mtplx serve --dry-run --json': ctx 262,144, 1 request, lossless (exact attention, no KV quant), native MTP depth 3, SSD session cache, native Qwen4 encoder. Runtime built from MTPLX's own uv.lock (fastapi 0.136.1, pydantic 2.13.4): the prep runtime's newer fastapi 0.168/pydantic 2.14 made every chat request fail (500). Same request profile as the llama.cpp Q3_K_XL qrec row: Qwen sampling T 0.6 / top_p 0.95 / top_k 20 / min_p 0 / presence 1.5, reasoning_effort omitted (Qwen4 has no 'medium'; default 'high'). Gates passed first: smoke + tool call; SSD restore across a server restart at 100K (TTFT 24.9 s cold vs 2.3 s restored, 32 tokens re-prefilled); 261,632-token prompt correct (TTFT 68.8 s, peak phys_footprint 39.0 GiB); MTP 66/69 drafts accepted. Real use over the full 26: phys_footprint median 35 GiB, peak 41 GiB, system wired up to 40.1 GiB, min free 18%, pressure warning in 4.5% of samples, no swap growth (llama.cpp Q3: ~36-37 GB combined). The first window start was refused with zero requests by a preflight false positive (the model id in the controller's own arguments; fixed). Standing llama.cpp server booted out for the window and restored after. Attribution judges were paced (user rule) after HTTP 429 rate limits; for design-alethiometer-case-v4 and -gear-mesh, gpt-6.2-sol took the Anthropic seat (claude-sonnet-5.5 sustained 429; coordinator-approved, judge-panel.json receipts). design-alethiometer-case-v4's split panel was resolved to model (dropped terminal newlines broke the explicit layout requirement). Stochastic, one run per task.
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
