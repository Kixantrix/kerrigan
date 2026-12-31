# Muse-Glimmer-1.5-30B (home Strix ai-02 R9700, Paiton 240 W, medium effort, N=4 co-run with Nano on the iGPU; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled with bench-client rows) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `paiton-glimmer-r9700-medium-n4-colo-cli-byok-v30`
- **Deployment:** self-hosted infrastructure
- **Harness:** Copilot CLI (BYOK) (stock CLI agent loop and tools); parallel tools on (v30)
- **Conditions/epochs:** MB-R3/byok/v30-glimmer-r9700-medium-n4-colo
- **Overall:** 20/26 (58%–89%) across 26 tasks; pass@1 77%
- **Outcomes:** 20 pass, 6 model fail, 0 budget noncompletion, 0 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 20/26 tasks
- **Verified time:** median [IQR] 57s [35–70]
- **Tokens per run (in / out):** 227,950 / 7,202
- **Throughput per request (median [p10–p90]):** input n/a tok/s, output n/a tok/s; cached 91% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** Implement × small
- **Avoid it for:** Design × medium, Research × small, Review and repair × medium

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 2 | 0/2 (0%–66%) | — | 620,884 / 17,586 |
| Experiment × large | 1 | 1/1 (21%–100%) | 61s | 275,083 / 5,991 |
| Experiment × medium | 1 | 1/1 (21%–100%) | 59s | 125,748 / 5,399 |
| Experiment × small | 1 | 1/1 (21%–100%) | 22s | 63,832 / 3,186 |
| Implement × medium | 6 | 5/6 (44%–97%) | 68s | 233,832 / 7,744 |
| Implement × small | 3 | 3/3 (44%–100%) | 64s | 126,291 / 5,129 |
| Operate × large | 1 | 1/1 (21%–100%) | 150s | 499,277 / 13,397 |
| Operate × small | 1 | 1/1 (21%–100%) | 14s | 48,600 / 1,488 |
| Orchestrate × large | 1 | 1/1 (21%–100%) | 126s | 561,207 / 11,255 |
| Orchestrate × medium | 1 | 0/1 (0%–79%) | — | 141,878 / 9,356 |
| Research × medium | 1 | 1/1 (21%–100%) | 38s | 66,083 / 3,263 |
| Research × small | 2 | 1/2 (9%–91%) | 36s | 75,398 / 3,309 |
| Review and repair × medium | 3 | 2/3 (21%–94%) | 71s | 224,917 / 7,721 |
| Understand and plan × small | 2 | 2/2 (34%–100%) | 42s | 147,902 / 3,559 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `model-failure-unclassified` | 3 | design-alethiometer-case-v4 repeat 1 (MB-R3/byok/v30-glimmer-r9700-medium-n4-colo) |
| `wrong-domain-rule` | 1 | design-alethiometer-gear-mesh repeat 1 (MB-R3/byok/v30-glimmer-r9700-medium-n4-colo) |
| `claimed-fix-not-implemented` | 1 | orchestrate-voice-integration-v6 repeat 1 (MB-R3/byok/v30-glimmer-r9700-medium-n4-colo) |
| `unsupported-defect-claim` | 1 | review-conflict-predictor-v4 repeat 1 (MB-R3/byok/v30-glimmer-r9700-medium-n4-colo) |

## Quality panel

6 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Home-lab Strix Halo box (Ryzen AI Max+ 395, 112 GiB GTT) over Tailscale; the bench drove an already-running server and never managed it. Weights/quant and drafter differ from the Mac MTPLX pack (see name), so this row is never pooled with Mac or cloud rows. Thinking on / reasoning medium as on the Mac split row; reasoning observed, effort level not characterised.
- Admission: served-context guardrail (context − 16,384 output tokens); budgets otherwise match the Mac Inkling split row.
- HARNESS: stock Copilot CLI 1.0.115 (the same pinned CLI + MXC native route, mb_action broker, tasks, budgets and grading as the cloud native rows), with a BYOK OpenAI-compatible provider pointing at the local endpoint: session.create inference.providers [{name mb-local, type openai, wireApi completions, baseUrl <endpoint>/v1}] and models [{id, maxPromptTokens 229,376, maxOutputTokens 32,768}], session model mb-local/<id>; no API key. The CLI sends its own system prompt, tool schema and history and does its own compaction; it sends no reasoning_effort and no top_k (server-side defaults decide them; StrixFold uses top_k 20 with its T/top_p). Offline mode with a fresh credential-free state dir; egress limited by seatbelt to the endpoint port; every model call reported isByok=true (a non-BYOK call ends the attempt). Epoch v30: allowMultipleToolCalls omitted, so the CLI default (parallel tool calls) applies; tool requests still reach the broker serially in arrival order and each counts as one action. Never pooled with bench-client rows of the same model.
- Effort: unlike the other BYOK rows, a transparent effort proxy (effort_proxy_v2) sets reasoning_effort (and chat_template_kwargs.reasoning_effort) on each chat request, because the CLI sends none; sampling is server-side. Glimmer's template turns effort into a 'Reasoning strength' system line (low 8, medium 32); Crucible renders Nano low/high/max, and medium as high. Text-only runs (no images). Single repeat per task; failures panel-attributed, with coordinator resolutions for split panels (MBR3-*-byok-v30/v31-resolution.json). Endpoint budgets and truncation check: none truncated.
- Co-run: Glimmer medium N=4 (R9700) and Nano high N=4 (iGPU) ran concurrently on ai-02 from the Mac harness (lane A layout under load); Nano was graded after release (deferred).
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
