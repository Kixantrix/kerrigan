# DeepSeek V4 Flash (home Strix, TWO boxes, ds4 pipeline Q4 over USB4, 8-task subset, split tools) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `deepseek-v4-flash-ds4-twobox-home-strix`
- **Deployment:** self-hosted infrastructure
- **Harness:** bench client (local adapter: Copilot CLI's tool set, own agent loop/prompting/history)
- **Conditions/epochs:** MB-R3/home-strix/twobox-dsv4-ds4q4
- **Overall:** 2/4 (15%–85%) across 4 tasks; pass@1 50%
- **Outcomes:** 2 pass, 1 model fail, 1 budget noncompletion, 1 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 2/4 tasks
- **Verified time:** median [IQR] 2317s [2078–2556]
- **Tokens per run (in / out):** 168,754 / 11,067
- **Throughput per request (median [p10–p90]):** input n/a tok/s, output n/a tok/s; cached 34% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / 124.3 kJ per run (remote GPU package power, amdgpu hwmon at 1 Hz × request wall time; excludes the client Mac)
- **Use it for:** no work type with ≥3 runs at ≥90% yet
- **Avoid it for:** no work type with ≥2 runs below 67%

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Experiment × small | 1 | 1/1 (21%–100%) | 2795s | 233,044 / 15,664 |
| Implement × small | 1 | 1/1 (21%–100%) | 1839s | 127,831 / 11,815 |
| Research × small | 1 | 0/1 (0%–79%) | — | 40,544 / 5,814 |
| Understand and plan × small | 1 | 0/1 (0%–79%) | — | 273,595 / 10,975 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `budget-noncompletion` | 1 | plan-pa-wave2-ownership repeat 1 (MB-R3/home-strix/twobox-dsv4-ds4q4) |
| `model-failure-unclassified` | 1 | research-cs-speech-stack-v4 repeat 1 (MB-R3/home-strix/twobox-dsv4-ds4q4) |

## Quality panel

2 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Home-lab Strix Halo box (Ryzen AI Max+ 395, 112 GiB GTT) over Tailscale; the bench drove an already-running server and never managed it. Weights/quant and drafter differ from the Mac MTPLX pack (see name), so this row is never pooled with Mac or cloud rows. Thinking on / reasoning medium as on the Mac split row; reasoning observed, effort level not characterised.
- Admission: served-context guardrail (context − 16,384 output tokens); budgets otherwise match the Mac Inkling split row.
- DeepSeek V4 Flash TWO-BOX ds4 pipeline (Q4KExperts...Q8Out-chat-v2-imatrix-0731, 153.33 GiB): coordinator ai-02 layers 0:21 serves HTTP, worker ai-01 layers 22:output, 32-bit activations over USB4 thunderbolt0; ctx 131,072, one session, no DSpark. Frozen 8-task subset only (infra replan, ~6 h DeepSeek time-box): window capped at 3 h, so 5 of 8 tasks ran and 3 stayed unrun. Client v25 drop-reasoning, 32,768 output cap (a 32K hit counts as runaway); temperature not sent (ds4 ignores client sampling in thinking mode). Energy here is the coordinator box only; both boxes' power, link bytes/errors and RTT are in MBR5-twobox-telemetry.json. Halogen on ai-01 was stopped for the window.
- 1 unscored physical attempt(s) (harness/environment), excluded from rates: cs-mismatch-stage-authority-v2 (runtime:The operation was aborted due to timeout)
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
