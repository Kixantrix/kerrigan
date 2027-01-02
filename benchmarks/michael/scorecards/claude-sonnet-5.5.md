# Claude Sonnet 5.5 scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `claude-sonnet-5.5`
- **Deployment:** cloud
- **Harness:** Copilot CLI (native MXC route); parallel tools off (v≤29)
- **Conditions/epochs:** MB-009r, MB-010r, MB-R3/anchors-exception-v13, MB-R3/anchors-v13, MB-R3/discovery-parity-v4, MB-R3/expanded-v5, MB-R3/gapfill-v8, MB-R3/mbr4-round4b-rerun-v19b, MB-R3/mbr4-round4b-v19, MB-R3/mbr4-round4c-cont-v21, MB-R3/mbr4-round4c-v20, MB-R3/mbr5-anchors-ewtt-b-v22c, MB-R3/mbr5-anchors-ewtt-v22, MB-R3/mbr5-round5-v22, MB-R3/models-fill-earlier-v13b, MB-R3/original-tooltip-v1, MB-R3/policy-tooltip-v2, MB-R3/successors-v7c
- **Overall:** 72/78 (84%–96%) across 26 tasks; pass@1 92%
- **Outcomes:** 72 pass, 6 model fail, 0 budget noncompletion, 0 unscored
- **pass^3:** 23/26 tasks with ≥3 runs
- **Pass-any:** 26/26 tasks
- **Verified time:** median [IQR] 29s [23–47]
- **Tokens per run (in / out):** 216,215 / 6,122
- **Throughput per request (median [p10–p90]):** input n/a tok/s, output n/a tok/s; cached 90% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.141/run ($10.15 total, 72/78 runs measured; rest unknown)
- **Cost breakdown per run (list-price share):** uncached input 27 tok (0%), cache read 205,295 tok (15%), cache write 22,646 tok (40%), output 6,371 tok (45%), reasoning 1,107 tok (in output)
- **List-price check:** estimate $0.141/run vs native $0.141/run (+0%; reasoning inside output)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** Experiment × large, Experiment × medium, Experiment × small, Implement × medium, Implement × small, Operate × large, Operate × small, Orchestrate × medium, Research × medium, Review and repair × medium, Understand and plan × small
- **Avoid it for:** Design × medium, Orchestrate × large, Research × small

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 6 | 4/6 (30%–90%) | 121s | 282,060 / 10,942 |
| Experiment × large | 3 | 3/3 (44%–100%) | 44s | 202,935 / 5,573 |
| Experiment × medium | 3 | 3/3 (44%–100%) | 28s | 75,407 / 3,343 |
| Experiment × small | 3 | 3/3 (44%–100%) | 25s | 68,239 / 2,715 |
| Implement × medium | 18 | 18/18 (82%–100%) | 34s | 219,628 / 7,772 |
| Implement × small | 9 | 9/9 (70%–100%) | 19s | 71,997 / 2,778 |
| Operate × large | 3 | 3/3 (44%–100%) | 140s | 633,065 / 21,206 |
| Operate × small | 3 | 3/3 (44%–100%) | 13s | 59,346 / 943 |
| Orchestrate × large | 3 | 1/3 (6%–79%) | 152s | 1,008,443 / 18,025 |
| Orchestrate × medium | 3 | 3/3 (44%–100%) | 41s | 148,044 / 5,390 |
| Research × medium | 3 | 3/3 (44%–100%) | 26s | 131,980 / 2,557 |
| Research × small | 6 | 4/6 (30%–90%) | 27s | 113,194 / 2,362 |
| Review and repair × medium | 9 | 9/9 (70%–100%) | 41s | 205,678 / 3,938 |
| Understand and plan × small | 6 | 6/6 (61%–100%) | 29s | 176,407 / 3,014 |

## Public anchors

- **Raw (upstream-comparable):** 18/21 (65%–95%)
- **Adjusted:** 18/21 (65%–95%)

| Anchor | Runs | Raw pass |
|---|---:|---:|
| anchor-swepro-ansible | 3 | 3/3 |
| anchor-swepro-element-web | 3 | 3/3 |
| anchor-swepro-openlibrary | 3 | 3/3 |
| anchor-swepro-qutebrowser | 3 | 0/3 |
| anchor-swepro-tutanota | 3 | 3/3 |
| anchor-tb-fix-git | 3 | 3/3 |
| anchor-tb-nginx-request-logging | 3 | 3/3 |

Public anchors are scored only here, never in work-type routing. Raw is upstream-comparable; adjusted excludes failures confined to disclosed flagged behaviours (`anchor-overspecified`). Graded on the shared Colima VM (effective 2 GiB / 2 CPU cap). nginx base calibrates 2/8 natively vs 1/8 retained (admission holds). ansible and qutebrowser are admitted as `public-anchor-as-is`. element-web and tutanota: host-architecture-unavailable (amd64 verifiers under arm64 emulation exceed their frozen 300/330 s budget at 1 CPU; blocked pending the user's Rosetta decision; never graded on the Linux boxes).

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `stale-derived-document` | 2 | design-alethiometer-case-v4 repeat 2 (MB-R3/expanded-v5) |
| `wrong-domain-rule` | 2 | orchestrate-sl-sim-phase-one repeat 1 (MB-R3/gapfill-v8) |
| `model-failure-unclassified` | 2 | research-serverless-cost-v4 repeat 1 (MB-R3/mbr5-round5-v22) |

## Quality panel

6 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Experiment × large: most reliable (cloud, pooled across conditions)
- Experiment × small: most reliable (cloud, pooled across conditions)
- Implement × medium: established (cloud, pooled across conditions)
- Implement × medium: provisional (cloud, pooled across conditions)
- Implement × medium: most reliable (cloud, pooled across conditions)
- Implement × small: provisional (cloud, pooled across conditions)
- Implement × small: most reliable (cloud, pooled across conditions)
- Operate × large: most reliable (cloud, pooled across conditions)
- Operate × small: most reliable (cloud, pooled across conditions)
- Orchestrate × large: most reliable (cloud, pooled across conditions)
- Research × medium: most reliable (cloud, pooled across conditions)
- Review and repair × medium: established (cloud, pooled across conditions)
- Review and repair × medium: provisional (cloud, pooled across conditions)
- Review and repair × medium: most reliable (cloud, pooled across conditions)
- Understand and plan × small: provisional (cloud, pooled across conditions)
- Understand and plan × small: most reliable (cloud, pooled across conditions)

## Caveats

- Selection role in admission: co-audited which tasks were admitted, fixed or retired.
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
