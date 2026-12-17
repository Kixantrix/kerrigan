# Qwen4-35B-A3B (home Strix ai-01, Halogen 0.23.2 ht4 + drafter-v2, 16 slots / 1M pool, Qwen sampling + server think penalty, full 26) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `halogen-qwen4-35b-a3b-0232-home-strix`
- **Deployment:** self-hosted infrastructure
- **Harness:** bench client (local adapter: Copilot CLI's tool set, own agent loop/prompting/history)
- **Conditions/epochs:** MB-R3/home-strix/ai01-qwen4-h0232-full
- **Overall:** 20/25 (61%–91%) across 25 tasks; pass@1 80%
- **Outcomes:** 20 pass, 5 model fail, 0 budget noncompletion, 0 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 20/25 tasks
- **Verified time:** median [IQR] 102s [68–152]
- **Tokens per run (in / out):** 398,712 / 22,259
- **Throughput per request (median [p10–p90]):** input 1996 [471–3184] tok/s, output 186 [119–236] tok/s; cached 92% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / 14.7 kJ per run (remote GPU package power, amdgpu hwmon at 1 Hz × request wall time; excludes the client Mac)
- **Use it for:** Implement × small, Review and repair × medium
- **Avoid it for:** Understand and plan × small

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 2 | 2/2 (34%–100%) | 823s | 1,860,435 / 88,710 |
| Experiment × large | 1 | 1/1 (21%–100%) | 113s | 220,201 / 15,056 |
| Experiment × medium | 1 | 1/1 (21%–100%) | 90s | 152,938 / 12,417 |
| Experiment × small | 1 | 1/1 (21%–100%) | 69s | 62,538 / 7,827 |
| Implement × medium | 5 | 4/5 (38%–96%) | 113s | 231,866 / 16,025 |
| Implement × small | 3 | 3/3 (44%–100%) | 73s | 170,211 / 12,210 |
| Operate × large | 1 | 0/1 (0%–79%) | — | 708,512 / 36,429 |
| Operate × small | 1 | 1/1 (21%–100%) | 24s | 33,340 / 2,352 |
| Orchestrate × large | 1 | 0/1 (0%–79%) | — | 1,550,233 / 50,663 |
| Orchestrate × medium | 1 | 0/1 (0%–79%) | — | 286,217 / 14,873 |
| Research × medium | 1 | 1/1 (21%–100%) | 35s | 68,727 / 3,850 |
| Research × small | 2 | 2/2 (34%–100%) | 98s | 103,992 / 12,424 |
| Review and repair × medium | 3 | 3/3 (44%–100%) | 165s | 324,820 / 23,547 |
| Understand and plan × small | 2 | 1/2 (9%–91%) | 126s | 155,907 / 11,677 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `model-failure-unclassified` | 4 | orchestrate-voice-integration-v6 repeat 1 (MB-R3/home-strix/ai01-qwen4-h0232-full) |
| `unsupported-defect-claim` | 1 | orchestrate-sl-sim-phase-one repeat 1 (MB-R3/home-strix/ai01-qwen4-h0232-full) |
| `wrong-domain-rule` | 1 | orchestrate-sl-sim-phase-one repeat 1 (MB-R3/home-strix/ai01-qwen4-h0232-full) |

## Quality panel

5 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Qwen4-35B-A3B on Halogen flash-server 0.23.2 (registry digest sha256:fb9fdb7d4e5a…), ai-01: Halogen's own ht4 checkpoint (18.4 GB) + n-gram lookup table + drafter-v2 (MTP depth-2; drafting for up to 64 requests), CTX 262,144 per request, 16 slots over one 1,048,576-position KV pool, MAX_TOK 32,768. Client sampling T 0.6 / top_p 0.95 / top_k 20 / min_p 0 (the Qwen4 card lists T 1.0 for thinking mode); presence penalty 1.5 server-side inside thinking only (HALOGEN_THINK_PRESENCE_PENALTY); history keeps prior reasoning (Qwen4 card: preserve_thinking on by default); reasoning_effort medium accepted. 32,768 output cap (a 32K hit counts as runaway; none occurred). ai-01 Flash-Next was stopped for the trial. Stochastic, single run per task.
- Home-lab Strix Halo box (Ryzen AI Max+ 395, 112 GiB GTT) over Tailscale; the bench drove an already-running server and never managed it. Weights/quant and drafter differ from the Mac MTPLX pack (see name), so this row is never pooled with Mac or cloud rows. Thinking on / reasoning medium as on the Mac split row; reasoning observed, effort level not characterised.
- Admission: served-context guardrail (context − 16,384 output tokens); budgets otherwise match the Mac Inkling split row.
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
