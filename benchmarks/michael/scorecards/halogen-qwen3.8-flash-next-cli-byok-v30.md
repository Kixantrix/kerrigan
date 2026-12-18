# Qwen3.8-Flash-Next (home Strix ai-01, Halogen 0.21.0 standing, 4 x 256K; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled with bench-client rows) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `halogen-qwen3.8-flash-next-cli-byok-v30`
- **Deployment:** self-hosted infrastructure
- **Harness:** Copilot CLI (BYOK) (stock CLI agent loop and tools); parallel tools on (v30)
- **Conditions/epochs:** MB-R3/byok/v30-fn-ai01
- **Overall:** 24/26 (76%–98%) across 26 tasks; pass@1 92%
- **Outcomes:** 24 pass, 2 model fail, 0 budget noncompletion, 0 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 24/26 tasks
- **Verified time:** median [IQR] 214s [165–357]
- **Tokens per run (in / out):** 372,501 / 22,323
- **Throughput per request (median [p10–p90]):** input n/a tok/s, output n/a tok/s; cached 96% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** Implement × medium, Implement × small, Review and repair × medium
- **Avoid it for:** Research × small

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 2 | 2/2 (34%–100%) | 454s | 558,988 / 36,298 |
| Experiment × large | 1 | 1/1 (21%–100%) | 314s | 507,488 / 26,227 |
| Experiment × medium | 1 | 1/1 (21%–100%) | 346s | 480,897 / 28,095 |
| Experiment × small | 1 | 1/1 (21%–100%) | 172s | 195,696 / 13,574 |
| Implement × medium | 6 | 6/6 (61%–100%) | 361s | 466,182 / 26,004 |
| Implement × small | 3 | 3/3 (44%–100%) | 162s | 107,688 / 12,764 |
| Operate × large | 1 | 1/1 (21%–100%) | 472s | 485,148 / 35,948 |
| Operate × small | 1 | 1/1 (21%–100%) | 74s | 71,922 / 5,030 |
| Orchestrate × large | 1 | 0/1 (0%–79%) | — | 1,106,058 / 45,325 |
| Orchestrate × medium | 1 | 1/1 (21%–100%) | 205s | 253,522 / 15,907 |
| Research × medium | 1 | 1/1 (21%–100%) | 119s | 110,743 / 9,271 |
| Research × small | 2 | 1/2 (9%–91%) | 125s | 140,428 / 7,752 |
| Review and repair × medium | 3 | 3/3 (44%–100%) | 330s | 510,276 / 30,160 |
| Understand and plan × small | 2 | 2/2 (34%–100%) | 197s | 211,870 / 14,063 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `unsupported-defect-claim` | 1 | orchestrate-sl-sim-phase-one repeat 1 (MB-R3/byok/v30-fn-ai01) |
| `wrong-domain-rule` | 1 | orchestrate-sl-sim-phase-one repeat 1 (MB-R3/byok/v30-fn-ai01) |
| `model-failure-unclassified` | 1 | research-serverless-cost-v4 repeat 1 (MB-R3/byok/v30-fn-ai01) |

## Quality panel

2 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Home-lab Strix Halo box (Ryzen AI Max+ 395, 112 GiB GTT) over Tailscale; the bench drove an already-running server and never managed it. Weights/quant and drafter differ from the Mac MTPLX pack (see name), so this row is never pooled with Mac or cloud rows. Thinking on / reasoning medium as on the Mac split row; reasoning observed, effort level not characterised.
- Admission: served-context guardrail (context − 16,384 output tokens); budgets otherwise match the Mac Inkling split row.
- HARNESS: stock Copilot CLI 1.0.115 (the same pinned CLI + MXC native route, mb_action broker, tasks, budgets and grading as the cloud native rows), with a BYOK OpenAI-compatible provider pointing at the local endpoint: session.create inference.providers [{name mb-local, type openai, wireApi completions, baseUrl <endpoint>/v1}] and models [{id, maxPromptTokens 229,376, maxOutputTokens 32,768}], session model mb-local/<id>; no API key. The CLI sends its own system prompt, tool schema and history and does its own compaction; it sends no reasoning_effort and no top_k (server-side defaults decide them; StrixFold uses top_k 20 with its T/top_p). Offline mode with a fresh credential-free state dir; egress limited by seatbelt to the endpoint port; every model call reported isByok=true (a non-BYOK call ends the attempt). Epoch v30: allowMultipleToolCalls omitted, so the CLI default (parallel tool calls) applies; tool requests still reach the broker serially in arrival order and each counts as one action. Never pooled with bench-client rows of the same model.
- Flash-Next served by ai-01's standing Halogen 0.21.0 (4 slots x 262,144, 1M pool, MTP drafter), unchanged during the run. Disclosed unscored attempts: 10 slots of the first pass ran while the executor Mac slept (idle sleep on battery, then lid-closed clamshell sleep) and 1 hit a scratch-directory harness fault; all 11 were rerun lid-open on AC under caffeinate (continuation root). orchestrate-sl-sim-phase-one's panel: gemini-4-neon took the gpt-5.6-sol seat (coordinator-approved) after gpt-5.6-sol twice exhausted its own action budget (judge-harness fault). Tune (8/8, exploratory), time split: MBR5-fn-byok.json.
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
