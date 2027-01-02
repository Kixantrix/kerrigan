# NemoChonk Nano 95B-A7B preview (home Strix ai-02, Crucible 0.63.0 + mb-split fractional E, vision on, high effort; IMAGE tasks only; HARNESS: Copilot CLI BYOK v31, harness host Mac; 2 repeats, never pooled) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `crucible-nano-splitE-vis-img-cli-byok-v31-mac`
- **Deployment:** self-hosted infrastructure
- **Harness:** Copilot CLI (BYOK) (stock CLI agent loop and tools); parallel tools on (v31)
- **Conditions/epochs:** MB-R3/byok/v31-nano-splitE-vis-img-mac
- **Overall:** 6/6 (61%–100%) across 3 tasks; pass@1 100%
- **Outcomes:** 6 pass, 0 model fail, 0 budget noncompletion, 0 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 3/3 tasks
- **Verified time:** median [IQR] 590s [529–921]
- **Tokens per run (in / out):** 3,669,772 / 63,859
- **Throughput per request (median [p10–p90]):** input n/a tok/s, output n/a tok/s; cached 99% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** no work type with ≥3 runs at ≥90% yet
- **Avoid it for:** no work type with ≥2 runs below 67%

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 2 | 2/2 (34%–100%) | 1119s | 6,806,379 / 90,358 |
| Review and repair × large | 2 | 2/2 (34%–100%) | 574s | 1,958,543 / 52,390 |
| Review and repair × medium | 2 | 2/2 (34%–100%) | 488s | 2,244,394 / 48,828 |

## Failure patterns

None observed in scored runs.

## Quality panel

0 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Home-lab Strix Halo box (Ryzen AI Max+ 395, 112 GiB GTT) over Tailscale; the bench drove an already-running server and never managed it. Weights/quant and drafter differ from the Mac MTPLX pack (see name), so this row is never pooled with Mac or cloud rows. Thinking on / reasoning medium as on the Mac split row; reasoning observed, effort level not characterised.
- Admission: served-context guardrail (context − 16,384 output tokens); budgets otherwise match the Mac Inkling split row.
- HARNESS: stock Copilot CLI 1.0.115 (the same pinned CLI + MXC native route, mb_action broker, tasks, budgets and grading as the cloud native rows), with a BYOK OpenAI-compatible provider pointing at the local endpoint: session.create inference.providers [{name mb-local, type openai, wireApi completions, baseUrl <endpoint>/v1}] and models [{id, maxPromptTokens 229,376, maxOutputTokens 32,768}], session model mb-local/<id>; no API key. The CLI sends its own system prompt, tool schema and history and does its own compaction; it sends no reasoning_effort and no top_k (server-side defaults decide them; StrixFold uses top_k 20 with its T/top_p). Offline mode with a fresh credential-free state dir; egress limited by seatbelt to the endpoint port; every model call reported isByok=true (a non-BYOK call ends the attempt). Epoch v30: allowMultipleToolCalls omitted, so the CLI default (parallel tool calls) applies; tool requests still reach the broker serially in arrival order and each counts as one action. Never pooled with bench-client rows of the same model.
- Image tasks only (the 3 image packages, 2 repeats each; view_image on, --vision 8). Engine: Crucible 0.63.0 + mb-split config E on ai-02 (R9700 capped at 210 W), vision tower in iGPU memory, high effort via the effort proxy; numerically equivalent to stock, not byte-identical. Harness host Mac (cross-host BYOK to ai-02 :8772; safety proofs mbr7-v31r54-mac-safety / mbr7-v31r56-mac-safety). Repeats ran in parallel and shared the Nano server with the live Clanker endpoint; timings are not compared. switch-v2 slots are superseded by switch-v4 reruns. The stock-Crucible control was skipped (coordinator).
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
