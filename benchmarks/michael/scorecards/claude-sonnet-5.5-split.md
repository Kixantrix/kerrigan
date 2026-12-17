# Claude Sonnet 5.5 (split tools control, single repeat, not pooled) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `claude-sonnet-5.5-split`
- **Deployment:** cloud
- **Harness:** Copilot CLI (native MXC route); parallel tools off (v≤29)
- **Conditions/epochs:** MB-R3/split-v1/mbr4-split-control-v19
- **Overall:** 16/17 (73%–99%) across 17 tasks; pass@1 94%
- **Outcomes:** 16 pass, 1 model fail, 0 budget noncompletion, 0 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 16/17 tasks
- **Verified time:** median [IQR] 33s [23–46]
- **Tokens per run (in / out):** 235,474 / 7,064
- **Throughput per request (median [p10–p90]):** input n/a tok/s, output n/a tok/s; cached 90% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.149/run ($2.54 total)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** Implement × medium, Implement × small
- **Avoid it for:** no work type with ≥2 runs below 67%

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 2 | 2/2 (34%–100%) | 87s | 284,073 / 11,445 |
| Experiment × large | 1 | 1/1 (21%–100%) | 46s | 224,983 / 5,697 |
| Experiment × small | 1 | 1/1 (21%–100%) | 23s | 62,656 / 2,577 |
| Implement × medium | 3 | 3/3 (44%–100%) | 45s | 283,008 / 7,673 |
| Implement × small | 3 | 3/3 (44%–100%) | 27s | 82,792 / 3,858 |
| Operate × large | 1 | 1/1 (21%–100%) | 155s | 619,497 / 22,797 |
| Operate × small | 1 | 1/1 (21%–100%) | 13s | 54,567 / 862 |
| Orchestrate × large | 1 | 0/1 (0%–79%) | — | 968,502 / 18,218 |
| Research × medium | 1 | 1/1 (21%–100%) | 24s | 128,813 / 2,257 |
| Review and repair × medium | 2 | 2/2 (34%–100%) | 33s | 102,612 / 4,294 |
| Understand and plan × small | 1 | 1/1 (21%–100%) | 18s | 73,275 / 1,607 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `wrong-domain-rule` | 1 | orchestrate-sl-sim-phase-one repeat 1 (MB-R3/split-v1/mbr4-split-control-v19) |

## Quality panel

1 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
