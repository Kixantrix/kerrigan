# Claude Sonnet 5.5 (Copilot CLI native, parallel tools ON v30; single repeat, control, not pooled) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `claude-sonnet-5.5-parallel-v30`
- **Deployment:** cloud
- **Harness:** Copilot CLI (native MXC route); parallel tools on (v30, CLI default)
- **Conditions/epochs:** MB-R3/cloud-v30-sonnet
- **Overall:** 25/26 (81%–99%) across 26 tasks; pass@1 96%
- **Outcomes:** 25 pass, 1 model fail, 0 budget noncompletion, 0 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 25/26 tasks
- **Verified time:** median [IQR] 26s [20–40]
- **Tokens per run (in / out):** 138,698 / 6,218
- **Throughput per request (median [p10–p90]):** input n/a tok/s, output n/a tok/s; cached 84% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.129/run ($3.35 total)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** Implement × medium, Implement × small, Review and repair × medium
- **Avoid it for:** Research × small

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 2 | 2/2 (34%–100%) | 94s | 168,511 / 13,335 |
| Experiment × large | 1 | 1/1 (21%–100%) | 39s | 121,809 / 5,572 |
| Experiment × medium | 1 | 1/1 (21%–100%) | 25s | 50,547 / 3,487 |
| Experiment × small | 1 | 1/1 (21%–100%) | 21s | 38,851 / 2,694 |
| Implement × medium | 6 | 6/6 (61%–100%) | 32s | 160,372 / 7,780 |
| Implement × small | 3 | 3/3 (44%–100%) | 19s | 67,365 / 2,372 |
| Operate × large | 1 | 1/1 (21%–100%) | 121s | 408,407 / 19,198 |
| Operate × small | 1 | 1/1 (21%–100%) | 12s | 46,127 / 968 |
| Orchestrate × large | 1 | 1/1 (21%–100%) | 124s | 484,730 / 19,800 |
| Orchestrate × medium | 1 | 1/1 (21%–100%) | 40s | 124,537 / 5,427 |
| Research × medium | 1 | 1/1 (21%–100%) | 24s | 68,330 / 2,899 |
| Research × small | 2 | 1/2 (9%–91%) | 24s | 75,694 / 2,426 |
| Review and repair × medium | 3 | 3/3 (44%–100%) | 33s | 122,898 / 3,458 |
| Understand and plan × small | 2 | 2/2 (34%–100%) | 27s | 120,684 / 2,964 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `model-failure-unclassified` | 1 | research-serverless-cost-v4 repeat 1 (MB-R3/cloud-v30-sonnet) |

## Quality panel

1 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Native epoch v30 control: the same pinned Copilot CLI + MXC route, tasks, budgets and grading as the frozen rows, with inference.allowMultipleToolCalls omitted so the CLI default (parallel tool calls) applies; earlier epochs pinned it false. One run per latest task (26), not pooled with the frozen row. Comparison with the frozen row (same 26 tasks, all its repeats): MBR5-parallel-tools-v30.json.
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
