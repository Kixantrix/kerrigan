# MAI Code 2 scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `mai-code-2`
- **Deployment:** cloud
- **Harness:** Copilot CLI (native MXC route); parallel tools off (v≤29)
- **Conditions/epochs:** MB-009r, MB-010r, MB-R3/anchors-exception-rerun-v13c, MB-R3/anchors-exception-v13, MB-R3/anchors-v13, MB-R3/discovery-parity-v4, MB-R3/expanded-v5, MB-R3/gapfill-v8, MB-R3/mbr4-round4b-rerun-v19b, MB-R3/mbr4-round4b-v19, MB-R3/mbr4-round4c-cont-v21, MB-R3/mbr4-round4c-v20, MB-R3/mbr5-anchors-ewtt-b-v22c, MB-R3/mbr5-anchors-ewtt-v22, MB-R3/mbr5-round5-v22, MB-R3/models-fill-earlier-v13b, MB-R3/original-tooltip-v1, MB-R3/policy-tooltip-v2, MB-R3/successors-v7c
- **Overall:** 68/78 (78%–93%) across 26 tasks; pass@1 87%
- **Outcomes:** 68 pass, 10 model fail, 0 budget noncompletion, 0 unscored
- **pass^3:** 22/26 tasks with ≥3 runs
- **Pass-any:** 24/26 tasks
- **Verified time:** median [IQR] 123s [81–207]
- **Tokens per run (in / out):** 356,324 / 7,373
- **Throughput per request (median [p10–p90]):** input n/a tok/s, output n/a tok/s; cached 87% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.052/run ($3.76 total, 72/78 runs measured; rest unknown)
- **Cost breakdown per run (list-price share):** uncached input 49,836 tok (48%), cache read 324,156 tok (16%), cache write 0 tok (0%), output 7,690 tok (37%), reasoning 2,590 tok (in output)
- **List-price check:** estimate $0.052/run vs native $0.052/run (-0%; reasoning inside output)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** Experiment × large, Experiment × medium, Experiment × small, Implement × medium, Implement × small, Operate × large, Operate × small, Orchestrate × large, Research × medium, Understand and plan × small
- **Avoid it for:** Design × medium, Orchestrate × medium, Research × small

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 6 | 3/6 (19%–81%) | 103s | 313,128 / 10,947 |
| Experiment × large | 3 | 3/3 (44%–100%) | 213s | 813,962 / 7,815 |
| Experiment × medium | 3 | 3/3 (44%–100%) | 143s | 253,200 / 8,077 |
| Experiment × small | 3 | 3/3 (44%–100%) | 57s | 93,907 / 2,500 |
| Implement × medium | 18 | 18/18 (82%–100%) | 132s | 337,170 / 8,167 |
| Implement × small | 9 | 9/9 (70%–100%) | 133s | 250,659 / 6,734 |
| Operate × large | 3 | 3/3 (44%–100%) | 278s | 762,581 / 13,618 |
| Operate × small | 3 | 3/3 (44%–100%) | 46s | 112,603 / 1,386 |
| Orchestrate × large | 3 | 3/3 (44%–100%) | 258s | 1,299,714 / 11,570 |
| Orchestrate × medium | 3 | 1/3 (6%–79%) | 214s | 292,664 / 10,910 |
| Research × medium | 3 | 3/3 (44%–100%) | 62s | 152,149 / 2,560 |
| Research × small | 6 | 3/6 (19%–81%) | 81s | 149,402 / 2,866 |
| Review and repair × medium | 9 | 7/9 (45%–94%) | 149s | 414,410 / 9,980 |
| Understand and plan × small | 6 | 6/6 (61%–100%) | 75s | 270,177 / 3,241 |

## Public anchors

- **Raw (upstream-comparable):** 17/21 (60%–92%)
- **Adjusted:** 17/20 (64%–95%)

| Anchor | Runs | Raw pass |
|---|---:|---:|
| anchor-swepro-ansible | 3 | 3/3 |
| anchor-swepro-element-web | 3 | 3/3 |
| anchor-swepro-openlibrary | 3 | 3/3 |
| anchor-swepro-qutebrowser | 3 | 0/3 |
| anchor-swepro-tutanota | 3 | 2/3 |
| anchor-tb-fix-git | 3 | 3/3 |
| anchor-tb-nginx-request-logging | 3 | 3/3 |

Public anchors are scored only here, never in work-type routing. Raw is upstream-comparable; adjusted excludes failures confined to disclosed flagged behaviours (`anchor-overspecified`). Graded on the shared Colima VM (effective 2 GiB / 2 CPU cap). nginx base calibrates 2/8 natively vs 1/8 retained (admission holds). ansible and qutebrowser are admitted as `public-anchor-as-is`. element-web and tutanota: host-architecture-unavailable (amd64 verifiers under arm64 emulation exceed their frozen 300/330 s budget at 1 CPU; blocked pending the user's Rosetta decision; never graded on the Linux boxes).

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `unsupported-defect-claim` | 4 | review-conflict-predictor-v4 repeat 2 (MB-R3/policy-tooltip-v2) |
| `wrong-domain-rule` | 3 | design-alethiometer-gear-mesh repeat 1 (MB-R3/expanded-v5) |
| `model-failure-unclassified` | 3 | research-serverless-cost-v4 repeat 1 (MB-R3/mbr5-round5-v22) |
| `claimed-fix-not-implemented` | 1 | orchestrate-voice-integration-v6 repeat 2 (MB-R3/mbr5-round5-v22) |

## Quality panel

10 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
