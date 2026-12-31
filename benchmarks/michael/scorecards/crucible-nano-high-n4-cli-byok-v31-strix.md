# NemoChonk Nano 95B-A7B preview (home Strix ai-02 iGPU, Crucible 0.63.0, high effort (medium requested, rendered as high), N=4 shared queue; HARNESS: Copilot CLI BYOK v31, harness host Strix ai-02; own host row, never pooled) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `crucible-nano-high-n4-cli-byok-v31-strix`
- **Deployment:** self-hosted infrastructure
- **Harness:** Copilot CLI (BYOK) (stock CLI agent loop and tools); parallel tools on (v31)
- **Conditions/epochs:** MB-R3/byok/v31-nano-crucible-high-n4-strix
- **Overall:** 24/26 (76%–98%) across 26 tasks; pass@1 92%
- **Outcomes:** 24 pass, 2 model fail, 0 budget noncompletion, 0 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 24/26 tasks
- **Verified time:** median [IQR] 597s [353–1049]
- **Tokens per run (in / out):** 536,739 / 30,444
- **Throughput per request (median [p10–p90]):** input n/a tok/s, output n/a tok/s; cached 96% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** Implement × medium, Implement × small
- **Avoid it for:** Review and repair × medium, Understand and plan × small

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 2 | 2/2 (34%–100%) | 1862s | 2,053,528 / 65,823 |
| Experiment × large | 1 | 1/1 (21%–100%) | 485s | 327,562 / 16,123 |
| Experiment × medium | 1 | 1/1 (21%–100%) | 764s | 211,770 / 26,619 |
| Experiment × small | 1 | 1/1 (21%–100%) | 242s | 81,396 / 8,962 |
| Implement × medium | 6 | 6/6 (61%–100%) | 766s | 370,537 / 27,541 |
| Implement × small | 3 | 3/3 (44%–100%) | 564s | 364,429 / 22,586 |
| Operate × large | 1 | 1/1 (21%–100%) | 2030s | 2,000,347 / 73,575 |
| Operate × small | 1 | 1/1 (21%–100%) | 121s | 48,322 / 3,642 |
| Orchestrate × large | 1 | 1/1 (21%–100%) | 1624s | 902,122 / 58,808 |
| Orchestrate × medium | 1 | 1/1 (21%–100%) | 1261s | 280,762 / 41,584 |
| Research × medium | 1 | 1/1 (21%–100%) | 332s | 95,966 / 12,620 |
| Research × small | 2 | 2/2 (34%–100%) | 341s | 108,629 / 11,556 |
| Review and repair × medium | 3 | 2/3 (21%–94%) | 884s | 510,370 / 37,166 |
| Understand and plan × small | 2 | 1/2 (9%–91%) | 573s | 417,513 / 25,170 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `ignored-existing-state` | 1 | plan-dashboard-waves-v2 repeat 1 (MB-R3/byok/v31-nano-crucible-high-n4-strix) |
| `unsupported-defect-claim` | 1 | review-conflict-predictor-v4 repeat 1 (MB-R3/byok/v31-nano-crucible-high-n4-strix) |

## Quality panel

2 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Home-lab Strix Halo box (Ryzen AI Max+ 395, 112 GiB GTT) over Tailscale; the bench drove an already-running server and never managed it. Weights/quant and drafter differ from the Mac MTPLX pack (see name), so this row is never pooled with Mac or cloud rows. Thinking on / reasoning medium as on the Mac split row; reasoning observed, effort level not characterised.
- Admission: served-context guardrail (context − 16,384 output tokens); budgets otherwise match the Mac Inkling split row.
- HARNESS: stock Copilot CLI 1.0.115 (the same pinned CLI + MXC native route, mb_action broker, tasks, budgets and grading as the cloud native rows), with a BYOK OpenAI-compatible provider pointing at the local endpoint: session.create inference.providers [{name mb-local, type openai, wireApi completions, baseUrl <endpoint>/v1}] and models [{id, maxPromptTokens 229,376, maxOutputTokens 32,768}], session model mb-local/<id>; no API key. The CLI sends its own system prompt, tool schema and history and does its own compaction; it sends no reasoning_effort and no top_k (server-side defaults decide them; StrixFold uses top_k 20 with its T/top_p). Offline mode with a fresh credential-free state dir; egress limited by seatbelt to the endpoint port; every model call reported isByok=true (a non-BYOK call ends the attempt). Epoch v30: allowMultipleToolCalls omitted, so the CLI default (parallel tool calls) applies; tool requests still reach the broker serially in arrival order and each counts as one action. Never pooled with bench-client rows of the same model.
- Effort: unlike the other BYOK rows, a transparent effort proxy (effort_proxy_v2) sets reasoning_effort (and chat_template_kwargs.reasoning_effort) on each chat request, because the CLI sends none; sampling is server-side. Glimmer's template turns effort into a 'Reasoning strength' system line (low 8, medium 32); Crucible renders Nano low/high/max, and medium as high. Text-only runs (no images). Single repeat per task; failures panel-attributed, with coordinator resolutions for split panels (MBR3-*-byok-v30/v31-resolution.json). Endpoint budgets and truncation check: none truncated.
- v31 harness host = Strix ai-02 (mbench uid, Bubblewrap + Landlock mbwrap, per-uid nft egress; safety proof mbr7-v31-safety, every calibration identical to the Mac's). Parity rule: pass rates compare across harness hosts, timings only within a host (tool calls run ~3x slower on the Strix harness). The model was on the same box's iGPU.
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
