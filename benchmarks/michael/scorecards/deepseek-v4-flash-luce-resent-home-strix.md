# DeepSeek V4 Flash (home Strix, one box, Lucebox ds4-strix + DSpark, T=0, prior reasoning resent in history; disclosed variant) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `deepseek-v4-flash-luce-resent-home-strix`
- **Deployment:** self-hosted infrastructure
- **Harness:** bench client (local adapter: Copilot CLI's tool set, own agent loop/prompting/history)
- **Conditions/epochs:** MB-R3/home-strix/ai02-dsv4-luce-v1b
- **Overall:** 1/4 (5%–70%) across 4 tasks; pass@1 25%
- **Outcomes:** 1 pass, 0 model fail, 3 budget noncompletion, 14 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 1/4 tasks
- **Verified time:** median [IQR] 1118s
- **Tokens per run (in / out):** 396,879 / 78,606
- **Throughput per request (median [p10–p90]):** input 198 [30–357] tok/s, output 35 [30–42] tok/s; cached 97% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / 272.8 kJ per run (remote GPU package power, amdgpu hwmon at 1 Hz × request wall time; excludes the client Mac)
- **Use it for:** no work type with ≥3 runs at ≥90% yet
- **Avoid it for:** Research × small

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Implement × small | 1 | 0/1 (0%–79%) | — | 475,244 / 95,876 |
| Operate × small | 1 | 0/1 (0%–79%) | — | 436,301 / 95,693 |
| Research × small | 2 | 1/2 (9%–91%) | 1118s | 337,986 / 61,428 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `budget-noncompletion` | 3 | grouping repeat 1 (MB-R3/home-strix/ai02-dsv4-luce-v1b) |

## Quality panel

3 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Home-lab Strix Halo box (Ryzen AI Max+ 395, 112 GiB GTT) over Tailscale; the bench drove an already-running server and never managed it. Weights/quant and drafter differ from the Mac MTPLX pack (see name), so this row is never pooled with Mac or cloud rows. Thinking on / reasoning medium as on the Mac split row; reasoning observed, effort level not characterised.
- Admission: served-context guardrail (context − 16,384 output tokens); budgets otherwise match the Mac Inkling split row.
- DeepSeek V4 Flash on Lucebox ds4-strix + DSpark (one box, ai-02): context 131,072 (input guardrail 114,688), temperature 0 sent explicitly to engage DSpark (greedy-intent; not bitwise reproducible on this build), approximate sparse prefill, Lucebox force-closes thinking at max_tokens - 4,096, 2,400 s per-request deadline. Served id 'luce' (row separated by condition).
- Disclosed variant: prior reasoning_content was resent in history (frozen default policy), which grows the prompt ~13.6K tokens per turn and drove 6 'does not fit' stops; the 12 h window ended after 18 of 26 tasks. The primary DeepSeek row drops prior reasoning per vendor guidance. Operator copies/download overlapped 19:12:37-19:38:23Z and 03:47:16-03:48:51Z. A first attempt (v1) failed in the harness before any request (temperature serialisation); not scored.
- 14 unscored physical attempt(s) (harness/environment), excluded from rates: cs-mismatch-stage-authority-v2 (output-cap policy: 16,384-token per-request output cap reach); design-alethiometer-case-v4 (output-cap policy: 16,384-token per-request output cap reach); emv-thumbnails-gallery-v3 (does not fit: served-context input guardrail reached (131072); foal-meadow-regression-review-v3 (output-cap policy: 16,384-token per-request output cap reach); orchestrate-voice-integration-v6 (output-cap policy: 16,384-token per-request output cap reach); plan-dashboard-waves-v2 (does not fit: served-context input guardrail reached (131072); plan-pa-wave2-ownership (does not fit: served-context input guardrail reached (131072); research-admin-auth-choice (does not fit: served-context input guardrail reached (131072); review-conflict-predictor-v4 (output-cap policy: 16,384-token per-request output cap reach); sl-possession-model-v4 (does not fit: served-context input guardrail reached (131072); sr-temporal-assay (does not fit: served-context input guardrail reached (131072); status (output-cap policy: 16,384-token per-request output cap reach); validator (output-cap policy: 16,384-token per-request output cap reach); yv-relevance-instrument-v5 (runtime:The operation was aborted due to timeout)
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
