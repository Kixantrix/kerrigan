# Inkling-2-mini (home Strix, Halogen 0.20.7 preview, split tools) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `inkling-2-mini-home-strix`
- **Deployment:** self-hosted infrastructure
- **Harness:** bench client (local adapter: Copilot CLI's tool set, own agent loop/prompting/history)
- **Conditions/epochs:** MB-R3/home-strix/ai01-halogen-ink-32k, MB-R3/home-strix/ai01-halogen-ink-32k-b, MB-R3/home-strix/ai01-halogen-ink-r5, MB-R3/home-strix/ai01-halogen-ink-v1, MB-R3/home-strix/ai01-halogen-ink-v2
- **Overall:** 20/26 (58%–89%) across 26 tasks; pass@1 77%
- **Outcomes:** 20 pass, 6 model fail, 0 budget noncompletion, 22 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 20/26 tasks
- **Verified time:** median [IQR] 297s [159–442]
- **Tokens per run (in / out):** 707,409 / 24,157
- **Throughput per request (median [p10–p90]):** input n/a tok/s, output n/a tok/s; cached 95% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.000/run ($0.00 total)
- **Peak memory / energy:** unknown / 40.6 kJ per run (remote GPU package power, amdgpu hwmon at 1 Hz × request wall time; excludes the client Mac)
- **Use it for:** Implement × medium, Implement × small
- **Avoid it for:** Design × medium, Research × small, Review and repair × medium, Understand and plan × small

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 2 | 0/2 (0%–66%) | — | 213,358 / 23,732 |
| Experiment × large | 1 | 1/1 (21%–100%) | 360s | 504,562 / 20,327 |
| Experiment × medium | 1 | 1/1 (21%–100%) | 278s | 301,804 / 15,818 |
| Experiment × small | 1 | 1/1 (21%–100%) | 157s | 225,229 / 9,083 |
| Implement × medium | 6 | 6/6 (61%–100%) | 360s | 623,361 / 26,604 |
| Implement × small | 3 | 3/3 (44%–100%) | 180s | 99,799 / 9,641 |
| Operate × large | 1 | 1/1 (21%–100%) | 2314s | 4,153,662 / 101,557 |
| Operate × small | 1 | 1/1 (21%–100%) | 40s | 41,714 / 2,041 |
| Orchestrate × large | 1 | 0/1 (0%–79%) | — | 2,393,063 / 36,948 |
| Orchestrate × medium | 1 | 1/1 (21%–100%) | 528s | 525,247 / 28,226 |
| Research × medium | 1 | 1/1 (21%–100%) | 159s | 143,240 / 8,663 |
| Research × small | 2 | 1/2 (9%–91%) | 147s | 116,314 / 7,430 |
| Review and repair × medium | 3 | 2/3 (21%–94%) | 864s | 1,466,848 / 40,541 |
| Understand and plan × small | 2 | 1/2 (9%–91%) | 310s | 502,327 / 16,460 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `stale-derived-document` | 1 | design-alethiometer-case-v4 repeat 1 (MB-R3/home-strix/ai01-halogen-ink-v2) |
| `wrong-domain-rule` | 1 | orchestrate-sl-sim-phase-one repeat 1 (MB-R3/home-strix/ai01-halogen-ink-v2) |
| `ignored-existing-state` | 1 | plan-dashboard-waves-v2 repeat 1 (MB-R3/home-strix/ai01-halogen-ink-v2) |
| `unsupported-defect-claim` | 1 | review-conflict-predictor-v4 repeat 1 (MB-R3/home-strix/ai01-halogen-ink-32k) |
| `runaway-generation` | 1 | design-alethiometer-gear-mesh repeat 1 (MB-R3/home-strix/ai01-halogen-ink-32k-b) |
| `model-failure-unclassified` | 1 | research-serverless-cost-v4 repeat 1 (MB-R3/home-strix/ai01-halogen-ink-r5) |

## Quality panel

6 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Home-lab Strix Halo box (Ryzen AI Max+ 395, 112 GiB GTT) over Tailscale; the bench drove an already-running server and never managed it. Weights/quant and drafter differ from the Mac MTPLX pack (see name), so this row is never pooled with Mac or cloud rows. Thinking on / reasoning medium as on the Mac split row; reasoning observed, effort level not characterised.
- Admission: served-context guardrail (context − 16,384 output tokens); budgets otherwise match the Mac Inkling split row.
- Halogen 0.20.7-inkling-PREVIEW build on ai-01 (Halogen-converted Inkling-2-Mini, MTP head; differs from the Lucebox, Strata and Mac packs); concurrency 1, 262,144 served-context guardrail, GPU-idle probe. v1 stopped every task at the first tool call (the preview returns tool-call id call_0 in every response; harness compatibility, unscored); v2 reran all 26 on client epoch v23 with the disclosed per-response id prefix.
- 22 unscored physical attempt(s) (harness/environment), excluded from rates: cs-mismatch-stage-authority-v2 (broker:duplicate_or_invalid_action); design-alethiometer-case-v4 (broker:duplicate_or_invalid_action); emv-thumbnails-gallery-v3 (broker:duplicate_or_invalid_action); foal-meadow-regression-review-v3 (broker:duplicate_or_invalid_action); grouping (broker:duplicate_or_invalid_action); orchestrate-voice-integration-v5 (broker:duplicate_or_invalid_action); plan-dashboard-waves-v2 (broker:duplicate_or_invalid_action); plan-pa-wave2-ownership (broker:duplicate_or_invalid_action); research-admin-auth-choice (broker:duplicate_or_invalid_action); research-cs-speech-stack-v4 (broker:duplicate_or_invalid_action); research-serverless-cost-v3 (broker:duplicate_or_invalid_action); review-conflict-predictor-v4 (broker:duplicate_or_invalid_action); selfhost-redeploy-state (broker:duplicate_or_invalid_action); sl-possession-model-v3 (broker:duplicate_or_invalid_action); sr-temporal-assay (broker:duplicate_or_invalid_action); status (broker:duplicate_or_invalid_action); validator (broker:duplicate_or_invalid_action); yv-relevance-instrument-v5 (external-stop-file); design-alethiometer-gear-mesh (output-cap policy: 16,384-token per-request output cap reach); review-conflict-predictor-v4 (output-cap policy: 16,384-token per-request output cap reach); vhs-room-registry-sync-v2 (output-cap policy: 16,384-token per-request output cap reach); design-alethiometer-gear-mesh (runtime:The operation was aborted due to timeout)
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
