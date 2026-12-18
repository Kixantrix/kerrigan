# DeepSeek-V4.1-Flash-1214 (home Strix, StrixFold TP2, 1M pool x 4 streams; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled with bench-client rows) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `strixfold-dsv41-1214-cli-byok-v30`
- **Deployment:** self-hosted infrastructure
- **Harness:** Copilot CLI (BYOK) (stock CLI agent loop and tools); parallel tools on (v30)
- **Conditions/epochs:** MB-R3/byok/v30-sf1214-1m
- **Overall:** 25/26 (81%–99%) across 26 tasks; pass@1 96%
- **Outcomes:** 25 pass, 1 model fail, 0 budget noncompletion, 0 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 25/26 tasks
- **Verified time:** median [IQR] 522s [357–908]
- **Tokens per run (in / out):** 453,766 / 32,064
- **Throughput per request (median [p10–p90]):** input n/a tok/s, output n/a tok/s; cached 87% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** Implement × medium, Implement × small, Review and repair × medium
- **Avoid it for:** no work type with ≥2 runs below 67%

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 2 | 2/2 (34%–100%) | 1247s | 1,172,428 / 54,348 |
| Experiment × large | 1 | 1/1 (21%–100%) | 522s | 307,678 / 23,452 |
| Experiment × medium | 1 | 1/1 (21%–100%) | 727s | 399,854 / 34,754 |
| Experiment × small | 1 | 1/1 (21%–100%) | 283s | 147,985 / 12,408 |
| Implement × medium | 6 | 6/6 (61%–100%) | 570s | 380,604 / 25,359 |
| Implement × small | 3 | 3/3 (44%–100%) | 472s | 230,965 / 26,630 |
| Operate × large | 1 | 1/1 (21%–100%) | 1177s | 1,473,084 / 51,572 |
| Operate × small | 1 | 1/1 (21%–100%) | 73s | 55,052 / 2,541 |
| Orchestrate × large | 1 | 1/1 (21%–100%) | 2370s | 987,961 / 102,844 |
| Orchestrate × medium | 1 | 0/1 (0%–79%) | — | 390,482 / 38,009 |
| Research × medium | 1 | 1/1 (21%–100%) | 496s | 133,739 / 20,305 |
| Research × small | 2 | 2/2 (34%–100%) | 399s | 146,240 / 17,286 |
| Review and repair × medium | 3 | 3/3 (44%–100%) | 1172s | 601,032 / 47,065 |
| Understand and plan × small | 2 | 2/2 (34%–100%) | 395s | 242,557 / 15,638 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `claimed-fix-not-implemented` | 1 | orchestrate-voice-integration-v6 repeat 1 (MB-R3/byok/v30-sf1214-1m) |
| `unsupported-defect-claim` | 1 | orchestrate-voice-integration-v6 repeat 1 (MB-R3/byok/v30-sf1214-1m) |

## Quality panel

1 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Home-lab Strix Halo box (Ryzen AI Max+ 395, 112 GiB GTT) over Tailscale; the bench drove an already-running server and never managed it. Weights/quant and drafter differ from the Mac MTPLX pack (see name), so this row is never pooled with Mac or cloud rows. Thinking on / reasoning medium as on the Mac split row; reasoning observed, effort level not characterised.
- Admission: served-context guardrail (context − 16,384 output tokens); budgets otherwise match the Mac Inkling split row.
- HARNESS: stock Copilot CLI 1.0.115 (the same pinned CLI + MXC native route, mb_action broker, tasks, budgets and grading as the cloud native rows), with a BYOK OpenAI-compatible provider pointing at the local endpoint: session.create inference.providers [{name mb-local, type openai, wireApi completions, baseUrl <endpoint>/v1}] and models [{id, maxPromptTokens 229,376, maxOutputTokens 32,768}], session model mb-local/<id>; no API key. The CLI sends its own system prompt, tool schema and history and does its own compaction; it sends no reasoning_effort and no top_k (server-side defaults decide them; StrixFold uses top_k 20 with its T/top_p). Offline mode with a fresh credential-free state dir; egress limited by seatbelt to the endpoint port; every model call reported isByok=true (a non-BYOK call ends the attempt). Epoch v30: allowMultipleToolCalls omitted, so the CLI default (parallel tool calls) applies; tool requests still reach the broker serially in arrival order and each counts as one action. Never pooled with bench-client rows of the same model.
- StrixFold 1214 served at CONTEXT 1,048,527 / STREAMS 4 (about 256K per agent, matching Flash-Next's 4 x 256K over a 1M pool; Config 1 shared 262K across 4 streams), same pack/lock/inputs as the bench-client row, one USB4 cable at ~9 Gb/s per direction (AMD host-to-host DMA cap without the H2H firmware setting; BIOS 3.06). Disclosed unscored attempts: a v29 run stopped by user decision for a link triage, a v30 tune stopped for the BIOS update, and a harness fault (node0 container started before /dev/dri after reboot). Time split and link telemetry by phase: MBR5-sf1214-byok.json.
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
