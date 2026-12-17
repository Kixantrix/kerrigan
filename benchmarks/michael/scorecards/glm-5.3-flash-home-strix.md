# GLM-5.3-Flash Q2 (home Strix, ds4, served-context cap, split tools) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `glm-5.3-flash-home-strix`
- **Deployment:** self-hosted infrastructure
- **Harness:** bench client (local adapter: Copilot CLI's tool set, own agent loop/prompting/history)
- **Conditions/epochs:** MB-R3/home-strix/ai02-glm-v1
- **Overall:** 5/5 (57%–100%) across 5 tasks; pass@1 100%
- **Outcomes:** 5 pass, 0 model fail, 0 budget noncompletion, 11 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 5/5 tasks
- **Verified time:** median [IQR] 2441s [2227–2708]
- **Tokens per run (in / out):** 299,771 / 21,368
- **Throughput per request (median [p10–p90]):** input n/a tok/s, output n/a tok/s; cached 98% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / 207.1 kJ per run (remote GPU package power, amdgpu hwmon at 1 Hz × request wall time; excludes the client Mac)
- **Use it for:** no work type with ≥3 runs at ≥90% yet
- **Avoid it for:** no work type with ≥2 runs below 67%

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Experiment × small | 1 | 1/1 (21%–100%) | 2975s | 324,787 / 29,317 |
| Implement × medium | 1 | 1/1 (21%–100%) | 2441s | 219,039 / 25,028 |
| Implement × small | 1 | 1/1 (21%–100%) | 704s | 52,153 / 7,385 |
| Research × small | 1 | 1/1 (21%–100%) | 2227s | 377,231 / 20,218 |
| Review and repair × medium | 1 | 1/1 (21%–100%) | 2708s | 525,646 / 24,890 |

## Failure patterns

None observed in scored runs.

## Quality panel

0 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Home-lab Strix Halo box (Ryzen AI Max+ 395, 112 GiB GTT) over Tailscale; the bench drove an already-running server and never managed it. Weights/quant and drafter differ from the Mac MTPLX pack (see name), so this row is never pooled with Mac or cloud rows. Thinking on / reasoning medium as on the Mac split row; reasoning observed, effort level not characterised.
- ds4 serves 65,536 context, so admission uses the served-context guardrail (65,536 − 16,384 output = 49,152 input tokens); tasks beyond it are unscored (do not fit).
- Stopped early by user: ~10 tok/s judged impractical (00:31Z, task 16/26; the in-flight voice-v5 task is user-stopped and unscored; 10 tasks unrun). Partial row: excluded from best-run selection unless its coverage wins.
- Background activity on ai-02 by its operator during this window: throttled weight download 17:20:55–19:18:40Z (40 MB/s in) and checksum verification 23:22:46Z–00:15:19Z (80 MB/s reads, idle I/O priority); timings in those spans may be affected.
- 5 tasks stopped on local_tool_contract_denied (a tool call outside the declared split schema). Response content is not retained, so model vs ds4 tool-parser cause is unattributed; these are unscored, not model failures.
- 11 unscored physical attempt(s) (harness/environment), excluded from rates: design-alethiometer-case-v4 (runtime:local_tool_contract_denied); foal-meadow-regression-review-v3 (output-cap policy: 16,384-token per-request output cap reach); orchestrate-voice-integration-v5 (external-stop-file); plan-dashboard-waves-v2 (output-cap policy: 16,384-token per-request output cap reach); plan-pa-wave2-ownership (runtime:local_tool_contract_denied); research-serverless-cost-v3 (runtime:local_tool_contract_denied); review-conflict-predictor-v4 (runtime:local_tool_contract_denied); selfhost-redeploy-state (runtime:local_tool_contract_denied); sl-possession-model-v3 (does not fit: served-context input guardrail reached (65536 ); status (output-cap policy: 16,384-token per-request output cap reach); validator (output-cap policy: 16,384-token per-request output cap reach)
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
