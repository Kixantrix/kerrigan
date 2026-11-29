# MAI Code 2 scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, review-conflict-predictor-v3, yv-relevance-instrument-v2.

- **Model ID:** `mai-code-2`
- **Deployment:** cloud
- **Conditions/epochs:** MB-009r, MB-010r, MB-R3/anchors-exception-rerun-v13c, MB-R3/anchors-exception-v13, MB-R3/anchors-v13, MB-R3/discovery-parity-v4, MB-R3/expanded-v5, MB-R3/foal-v6, MB-R3/gapfill-v8, MB-R3/models-fill-earlier-v13b, MB-R3/original-tooltip-v1, MB-R3/policy-tooltip-v2, MB-R3/successors-v7c
- **Overall:** 58/66 (78%–94%) across 22 tasks; pass@1 88%
- **pass^3:** 18/22 tasks with ≥3 runs
- **Pass-any:** 21/22 tasks
- **Verified time:** median [IQR] 112s [70–205]
- **Tokens per run (in / out):** 356,957 / 6,966
- **Cost:** $0.053/run ($3.15 total, 59/66 runs measured; rest unknown)
- **Cost breakdown per run (list-price share):** uncached input 53,160 tok (50%), cache read 329,524 tok (15%), cache write 0 tok (0%), output 7,398 tok (35%), reasoning 2,524 tok (in output)
- **List-price check:** estimate $0.053/run vs native $0.053/run (+0%; reasoning inside output)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** Experiment × large, Experiment × small, Implement × medium, Implement × small, Operate × large, Operate × small, Orchestrate × large, Research × medium, Research × small, Understand and plan × small
- **Avoid it for:** Design × medium, Experiment × medium, Orchestrate × medium

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 6 | 3/6 (19%–81%) | 103s | 313,128 / 10,947 |
| Experiment × large | 3 | 3/3 (44%–100%) | 213s | 813,962 / 7,815 |
| Experiment × medium | 3 | 1/3 (6%–79%) | 119s | 268,201 / 6,711 |
| Experiment × small | 3 | 3/3 (44%–100%) | 57s | 93,907 / 2,500 |
| Implement × medium | 9 | 9/9 (70%–100%) | 154s | 333,223 / 8,481 |
| Implement × small | 9 | 9/9 (70%–100%) | 133s | 250,659 / 6,734 |
| Operate × large | 3 | 3/3 (44%–100%) | 278s | 762,581 / 13,618 |
| Operate × small | 3 | 3/3 (44%–100%) | 46s | 112,603 / 1,386 |
| Orchestrate × large | 3 | 3/3 (44%–100%) | 258s | 1,299,714 / 11,570 |
| Orchestrate × medium | 3 | 2/3 (21%–94%) | 202s | 261,729 / 8,536 |
| Research × medium | 3 | 3/3 (44%–100%) | 62s | 152,149 / 2,560 |
| Research × small | 6 | 6/6 (61%–100%) | 64s | 140,541 / 2,124 |
| Review and repair × medium | 9 | 7/9 (45%–94%) | 149s | 442,671 / 8,249 |
| Understand and plan × small | 3 | 3/3 (44%–100%) | 56s | 101,202 / 2,026 |

## Public anchors

- **Raw (upstream-comparable):** 12/15 (55%–93%)
- **Adjusted:** 12/15 (55%–93%)

| Anchor | Runs | Raw pass |
|---|---:|---:|
| anchor-swepro-ansible | 3 | 3/3 |
| anchor-swepro-openlibrary | 3 | 3/3 |
| anchor-swepro-qutebrowser | 3 | 0/3 |
| anchor-tb-fix-git | 3 | 3/3 |
| anchor-tb-nginx-request-logging | 3 | 3/3 |

Public anchors are scored only here, never in work-type routing. Raw is upstream-comparable; adjusted excludes failures confined to disclosed flagged behaviours (`anchor-overspecified`). Graded on the shared Colima VM (effective 2 GiB / 2 CPU cap). nginx base calibrates 2/8 natively vs 1/8 retained (admission holds). ansible and qutebrowser are admitted as `public-anchor-as-is`. element-web and tutanota: host-resource-unavailable (blocked pending user decision).

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `unsupported-defect-claim` | 3 | review-conflict-predictor-v4 repeat 2 (MB-R3/policy-tooltip-v2) |
| `wrong-domain-rule` | 3 | design-alethiometer-gear-mesh repeat 1 (MB-R3/expanded-v5) |
| `spec-misread` | 2 | yv-relevance-instrument-v4 repeat 1 (MB-R3/expanded-v5) |

## Quality panel

8 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
