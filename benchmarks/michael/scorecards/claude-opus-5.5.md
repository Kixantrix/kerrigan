# Claude Opus 5.5 scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, review-conflict-predictor-v3, yv-relevance-instrument-v2.

- **Model ID:** `claude-opus-5.5`
- **Deployment:** cloud
- **Conditions/epochs:** MB-R3/anchors-exception-rerun-v13d, MB-R3/anchors-exception-v13, MB-R3/anchors-v13, MB-R3/models-fill-v13, MB-R3/models-screen-v11, MB-R3/models-screen-v12b
- **Overall:** 63/65 (89%–99%) across 22 tasks; pass@1 97%
- **pass^3:** 19/21 tasks with ≥3 runs
- **Pass-any:** 22/22 tasks
- **Verified time:** median [IQR] 61s [40–88]
- **Tokens per run (in / out):** 329,796 / 10,061
- **Cost:** $0.395/run ($25.70 total)
- **Cost breakdown per run (list-price share):** uncached input 33 tok (0%), cache read 303,085 tok (15%), cache write 26,678 tok (34%), output 10,061 tok (51%), reasoning 2,250 tok (in output)
- **List-price check:** estimate $0.395/run vs native $0.395/run (+0%; reasoning inside output)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** Experiment × large, Experiment × medium, Experiment × small, Implement × medium, Implement × small, Operate × large, Operate × small, Orchestrate × medium, Research × medium, Research × small, Review and repair × medium, Understand and plan × small
- **Avoid it for:** Orchestrate × large

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 6 | 5/6 (44%–97%) | 56s | 412,821 / 17,880 |
| Experiment × large | 3 | 3/3 (44%–100%) | 67s | 211,534 / 7,076 |
| Experiment × medium | 3 | 3/3 (44%–100%) | 63s | 127,847 / 6,442 |
| Experiment × small | 3 | 3/3 (44%–100%) | 38s | 108,235 / 3,152 |
| Implement × medium | 9 | 9/9 (70%–100%) | 87s | 366,286 / 11,527 |
| Implement × small | 9 | 9/9 (70%–100%) | 61s | 108,082 / 6,161 |
| Operate × large | 3 | 3/3 (44%–100%) | 276s | 1,076,240 / 34,220 |
| Operate × small | 3 | 3/3 (44%–100%) | 27s | 106,343 / 1,864 |
| Orchestrate × large | 3 | 2/3 (21%–94%) | 318s | 1,557,164 / 33,858 |
| Orchestrate × medium | 3 | 3/3 (44%–100%) | 86s | 285,466 / 8,595 |
| Research × medium | 3 | 3/3 (44%–100%) | 39s | 173,649 / 3,288 |
| Research × small | 5 | 5/5 (57%–100%) | 39s | 151,916 / 3,116 |
| Review and repair × medium | 9 | 9/9 (70%–100%) | 86s | 303,609 / 7,793 |
| Understand and plan × small | 3 | 3/3 (44%–100%) | 26s | 86,338 / 2,097 |

## Public anchors

- **Raw (upstream-comparable):** 15/15 (80%–100%)
- **Adjusted:** 15/15 (80%–100%)

| Anchor | Runs | Raw pass |
|---|---:|---:|
| anchor-swepro-ansible | 3 | 3/3 |
| anchor-swepro-openlibrary | 3 | 3/3 |
| anchor-swepro-qutebrowser | 3 | 3/3 |
| anchor-tb-fix-git | 3 | 3/3 |
| anchor-tb-nginx-request-logging | 3 | 3/3 |

Public anchors are scored only here, never in work-type routing. Raw is upstream-comparable; adjusted excludes failures confined to disclosed flagged behaviours (`anchor-overspecified`). Graded on the shared Colima VM (effective 2 GiB / 2 CPU cap). nginx base calibrates 2/8 natively vs 1/8 retained (admission holds). ansible and qutebrowser are admitted as `public-anchor-as-is`. element-web and tutanota: host-resource-unavailable (blocked pending user decision).

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `wrong-domain-rule` | 2 | design-alethiometer-gear-mesh repeat 1 (MB-R3/models-screen-v11) |
| `unsupported-defect-claim` | 1 | orchestrate-sl-sim-phase-one repeat 1 (MB-R3/models-screen-v12b) |

## Quality panel

2 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
