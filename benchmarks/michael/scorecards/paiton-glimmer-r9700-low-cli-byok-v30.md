# Muse-Glimmer-1.5-30B (home Strix ai-02 R9700, Paiton 240 W, low effort, N=1; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled with bench-client rows) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `paiton-glimmer-r9700-low-cli-byok-v30`
- **Deployment:** self-hosted infrastructure
- **Harness:** Copilot CLI (BYOK) (stock CLI agent loop and tools); parallel tools on (v30)
- **Conditions/epochs:** MB-R3/byok/v30-glimmer-r9700-low
- **Overall:** 23/26 (71%–96%) across 26 tasks; pass@1 88%
- **Outcomes:** 23 pass, 3 model fail, 0 budget noncompletion, 0 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 23/26 tasks
- **Verified time:** median [IQR] 26s [20–33]
- **Tokens per run (in / out):** 159,915 / 4,400
- **Throughput per request (median [p10–p90]):** input n/a tok/s, output n/a tok/s; cached 90% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** Implement × medium, Implement × small
- **Avoid it for:** Design × medium, Research × small, Review and repair × medium

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 2 | 1/2 (9%–91%) | 29s | 229,231 / 6,979 |
| Experiment × large | 1 | 1/1 (21%–100%) | 29s | 149,377 / 4,660 |
| Experiment × medium | 1 | 1/1 (21%–100%) | 26s | 129,332 / 5,143 |
| Experiment × small | 1 | 1/1 (21%–100%) | 16s | 41,571 / 2,360 |
| Implement × medium | 6 | 6/6 (61%–100%) | 26s | 181,059 / 4,596 |
| Implement × small | 3 | 3/3 (44%–100%) | 22s | 71,533 / 3,101 |
| Operate × large | 1 | 1/1 (21%–100%) | 56s | 394,995 / 8,795 |
| Operate × small | 1 | 1/1 (21%–100%) | 12s | 45,728 / 1,143 |
| Orchestrate × large | 1 | 1/1 (21%–100%) | 61s | 525,116 / 8,652 |
| Orchestrate × medium | 1 | 1/1 (21%–100%) | 41s | 111,654 / 6,128 |
| Research × medium | 1 | 1/1 (21%–100%) | 18s | 63,039 / 2,652 |
| Research × small | 2 | 1/2 (9%–91%) | 20s | 63,798 / 2,529 |
| Review and repair × medium | 3 | 2/3 (21%–94%) | 32s | 219,032 / 4,705 |
| Understand and plan × small | 2 | 2/2 (34%–100%) | 19s | 76,430 / 2,428 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `wrong-domain-rule` | 1 | design-alethiometer-gear-mesh repeat 1 (MB-R3/byok/v30-glimmer-r9700-low) |
| `model-failure-unclassified` | 1 | research-serverless-cost-v4 repeat 1 (MB-R3/byok/v30-glimmer-r9700-low) |
| `unsupported-defect-claim` | 1 | review-conflict-predictor-v4 repeat 1 (MB-R3/byok/v30-glimmer-r9700-low) |

## Quality panel

3 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Home-lab Strix Halo box (Ryzen AI Max+ 395, 112 GiB GTT) over Tailscale; the bench drove an already-running server and never managed it. Weights/quant and drafter differ from the Mac MTPLX pack (see name), so this row is never pooled with Mac or cloud rows. Thinking on / reasoning medium as on the Mac split row; reasoning observed, effort level not characterised.
- Admission: served-context guardrail (context − 16,384 output tokens); budgets otherwise match the Mac Inkling split row.
- HARNESS: stock Copilot CLI 1.0.115 (the same pinned CLI + MXC native route, mb_action broker, tasks, budgets and grading as the cloud native rows), with a BYOK OpenAI-compatible provider pointing at the local endpoint: session.create inference.providers [{name mb-local, type openai, wireApi completions, baseUrl <endpoint>/v1}] and models [{id, maxPromptTokens 229,376, maxOutputTokens 32,768}], session model mb-local/<id>; no API key. The CLI sends its own system prompt, tool schema and history and does its own compaction; it sends no reasoning_effort and no top_k (server-side defaults decide them; StrixFold uses top_k 20 with its T/top_p). Offline mode with a fresh credential-free state dir; egress limited by seatbelt to the endpoint port; every model call reported isByok=true (a non-BYOK call ends the attempt). Epoch v30: allowMultipleToolCalls omitted, so the CLI default (parallel tool calls) applies; tool requests still reach the broker serially in arrival order and each counts as one action. Never pooled with bench-client rows of the same model.
- Effort: unlike the other BYOK rows, a transparent effort proxy (effort_proxy_v2) sets reasoning_effort (and chat_template_kwargs.reasoning_effort) on each chat request, because the CLI sends none; sampling is server-side. Glimmer's template turns effort into a 'Reasoning strength' system line (low 8, medium 32); Crucible renders Nano low/high/max, and medium as high. Text-only runs (no images). Single repeat per task; failures panel-attributed, with coordinator resolutions for split panels (MBR3-*-byok-v30/v31-resolution.json). Endpoint budgets and truncation check: none truncated.
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
