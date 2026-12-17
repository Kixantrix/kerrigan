# DeepSeek V4 Flash (home Strix, one box, Lucebox ds4-strix + DSpark, T=0, split tools) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `deepseek-v4-flash-luce-home-strix`
- **Deployment:** self-hosted infrastructure
- **Harness:** bench client (local adapter: Copilot CLI's tool set, own agent loop/prompting/history)
- **Conditions/epochs:** MB-R3/home-strix/ai02-dsv4-luce-v2, MB-R3/home-strix/ai02-dsv4-luce-v2s8
- **Overall:** 0/3 (0%–56%) across 3 tasks; pass@1 0%
- **Outcomes:** 0 pass, 0 model fail, 3 budget noncompletion, 3 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 0/3 tasks
- **Verified time:** median [IQR] —
- **Tokens per run (in / out):** 450,526 / 65,897
- **Throughput per request (median [p10–p90]):** input 244 [27–385] tok/s, output 34 [30–41] tok/s; cached 97% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / 272.1 kJ per run (remote GPU package power, amdgpu hwmon at 1 Hz × request wall time; excludes the client Mac)
- **Use it for:** no work type with ≥3 runs at ≥90% yet
- **Avoid it for:** Implement × small

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Experiment × small | 1 | 0/1 (0%–79%) | — | 302,410 / 54,399 |
| Implement × small | 2 | 0/2 (0%–66%) | — | 524,584 / 71,646 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `budget-noncompletion` | 3 | sr-temporal-assay repeat 1 (MB-R3/home-strix/ai02-dsv4-luce-v2) |

## Quality panel

3 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Home-lab Strix Halo box (Ryzen AI Max+ 395, 112 GiB GTT) over Tailscale; the bench drove an already-running server and never managed it. Weights/quant and drafter differ from the Mac MTPLX pack (see name), so this row is never pooled with Mac or cloud rows. Thinking on / reasoning medium as on the Mac split row; reasoning observed, effort level not characterised.
- Admission: served-context guardrail (context − 16,384 output tokens); budgets otherwise match the Mac Inkling split row.
- DeepSeek V4 Flash on Lucebox ds4-strix + DSpark (one box, ai-02): context 131,072 (input guardrail 114,688), temperature 0 sent explicitly to engage DSpark (greedy-intent; not bitwise reproducible on this build), approximate sparse prefill, Lucebox force-closes thinking at max_tokens - 4,096, 2,400 s per-request deadline. Served id 'luce' (row separated by condition).
- Primary row, DISCLOSED PARTIAL: drop prior reasoning_content (DeepSeek API guidance, client v25) and a 32,768 output cap (input guardrail 98,304; a 32K hit counts as runaway); Lucebox narrows thinking to 28,672. Window v2 (26 tasks) was stopped after 3 tasks by an infra replan (user-delegated) and continued as v2s8 on the frozen 8-task subset; the coordinator stopped v2s8 after 3 tasks (no pass in its first 2, so it could no longer tie Halogen's 8/8). Tasks cut by those stops are unscored (external stop); untried tasks were never run. A first 30 h v2 prepare was refused by the 12 h remote-window cap before any request.
- 3 unscored physical attempt(s) (harness/environment), excluded from rates: selfhost-redeploy-state (external-stop-file); research-cs-speech-stack-v4 (external-stop-file); sr-temporal-assay (does not fit: served-context input guardrail reached (131072)
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
