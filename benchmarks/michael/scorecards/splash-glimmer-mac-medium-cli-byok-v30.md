# Muse-Glimmer-1.5-30B (Mac M5 Max, Splash 1.9.3 INT4 + DFlash-2, medium effort; 8-task subset; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `splash-glimmer-mac-medium-cli-byok-v30`
- **Deployment:** local laptop
- **Harness:** Copilot CLI (BYOK) (stock CLI agent loop and tools); parallel tools on (v30)
- **Conditions/epochs:** MB-R3/byok/v30-glimmer-mac-splash-medium-8task
- **Overall:** 8/8 (68%–100%) across 8 tasks; pass@1 100%
- **Outcomes:** 8 pass, 0 model fail, 0 budget noncompletion, 0 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 8/8 tasks
- **Verified time:** median [IQR] 49s [38–76]
- **Tokens per run (in / out):** 228,686 / 5,890
- **Throughput per request (median [p10–p90]):** input n/a tok/s, output n/a tok/s; cached 94% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** no work type with ≥3 runs at ≥90% yet
- **Avoid it for:** no work type with ≥2 runs below 67%

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Experiment × small | 1 | 1/1 (21%–100%) | 32s | 64,182 / 3,406 |
| Implement × medium | 1 | 1/1 (21%–100%) | 88s | 417,563 / 7,713 |
| Implement × small | 1 | 1/1 (21%–100%) | 52s | 71,963 / 5,714 |
| Operate × large | 1 | 1/1 (21%–100%) | 150s | 510,425 / 13,799 |
| Research × medium | 1 | 1/1 (21%–100%) | 39s | 65,436 / 3,344 |
| Research × small | 1 | 1/1 (21%–100%) | 35s | 73,876 / 3,486 |
| Review and repair × medium | 1 | 1/1 (21%–100%) | 47s | 172,703 / 3,626 |
| Understand and plan × small | 1 | 1/1 (21%–100%) | 72s | 453,342 / 6,033 |

## Failure patterns

None observed in scored runs.

## Quality panel

0 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Local co-tenancy: resident idle Colima/pa-dev-postgres; sleep-affected timings excluded; never pooled with cloud.
- Overall combines local adapter epochs (v9b, v9d, v12b) that share the 64 KiB input cap; v12b also passes multiple tool calls and raised the protocol event-count cap. Per-epoch cells are in the matrix; later epochs run concurrently with cloud cohorts.
- HARNESS: stock Copilot CLI 1.0.115 (the same pinned CLI + MXC native route, mb_action broker, tasks, budgets and grading as the cloud native rows), with a BYOK OpenAI-compatible provider pointing at the local endpoint: session.create inference.providers [{name mb-local, type openai, wireApi completions, baseUrl <endpoint>/v1}] and models [{id, maxPromptTokens 229,376, maxOutputTokens 32,768}], session model mb-local/<id>; no API key. The CLI sends its own system prompt, tool schema and history and does its own compaction; it sends no reasoning_effort and no top_k (server-side defaults decide them; StrixFold uses top_k 20 with its T/top_p). Offline mode with a fresh credential-free state dir; egress limited by seatbelt to the endpoint port; every model call reported isByok=true (a non-BYOK call ends the attempt). Epoch v30: allowMultipleToolCalls omitted, so the CLI default (parallel tool calls) applies; tool requests still reach the broker serially in arrival order and each counts as one action. Never pooled with bench-client rows of the same model.
- Effort: unlike the other BYOK rows, a transparent effort proxy (effort_proxy_v2) sets reasoning_effort (and chat_template_kwargs.reasoning_effort) on each chat request, because the CLI sends none; sampling is server-side. Glimmer's template turns effort into a 'Reasoning strength' system line (low 8, medium 32); Crucible renders Nano low/high/max, and medium as high. Text-only runs (no images). Single repeat per task; failures panel-attributed, with coordinator resolutions for split panels (MBR3-*-byok-v30/v31-resolution.json). Endpoint budgets and truncation check: none truncated.
- 8-task tuning subset only (not the full 26); a local-laptop row on the Mac's Splash server.
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
