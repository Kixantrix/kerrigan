# MAI Code 2 (split tools control, single repeat, not pooled) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `mai-code-2-split`
- **Deployment:** cloud
- **Harness:** Copilot CLI (native MXC route); parallel tools off (v≤29)
- **Conditions/epochs:** MB-R3/split-v1/mbr4-split-control-v19
- **Overall:** 14/17 (59%–94%) across 17 tasks; pass@1 82%
- **Outcomes:** 14 pass, 3 model fail, 0 budget noncompletion, 0 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 14/17 tasks
- **Verified time:** median [IQR] 119s [75–159]
- **Tokens per run (in / out):** 311,084 / 8,192
- **Throughput per request (median [p10–p90]):** input n/a tok/s, output n/a tok/s; cached 88% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.046/run ($0.79 total)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** Implement × medium, Implement × small
- **Avoid it for:** Design × medium, Review and repair × medium

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 2 | 0/2 (0%–66%) | — | 260,750 / 9,728 |
| Experiment × large | 1 | 1/1 (21%–100%) | 187s | 860,641 / 8,239 |
| Experiment × small | 1 | 1/1 (21%–100%) | 92s | 103,953 / 5,311 |
| Implement × medium | 3 | 3/3 (44%–100%) | 117s | 245,133 / 6,714 |
| Implement × small | 3 | 3/3 (44%–100%) | 134s | 154,117 / 7,883 |
| Operate × large | 1 | 1/1 (21%–100%) | 276s | 604,333 / 17,107 |
| Operate × small | 1 | 1/1 (21%–100%) | 55s | 113,326 / 1,496 |
| Orchestrate × large | 1 | 1/1 (21%–100%) | 316s | 1,113,394 / 18,019 |
| Research × medium | 1 | 1/1 (21%–100%) | 78s | 178,305 / 2,949 |
| Review and repair × medium | 2 | 1/2 (9%–91%) | 120s | 262,210 / 10,674 |
| Understand and plan × small | 1 | 1/1 (21%–100%) | 40s | 70,800 / 1,554 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `stale-derived-document` | 1 | design-alethiometer-case-v4 repeat 1 (MB-R3/split-v1/mbr4-split-control-v19) |
| `wrong-domain-rule` | 1 | design-alethiometer-gear-mesh repeat 1 (MB-R3/split-v1/mbr4-split-control-v19) |
| `model-failure-unclassified` | 1 | review-conflict-predictor-v4 repeat 1 (MB-R3/split-v1/mbr4-split-control-v19) |

## Quality panel

3 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
