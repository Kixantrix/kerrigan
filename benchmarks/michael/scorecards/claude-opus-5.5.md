# Claude Opus 5.5 scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `claude-opus-5.5`
- **Deployment:** cloud
- **Harness:** Copilot CLI (native MXC route); parallel tools off (v≤29)
- **Conditions/epochs:** MB-R3/anchors-exception-rerun-v13d, MB-R3/anchors-exception-v13, MB-R3/anchors-v13, MB-R3/mbr4-round4b-rerun-v19b, MB-R3/mbr4-round4b-v19, MB-R3/mbr4-round4c-cont-v21, MB-R3/mbr4-round4c-v20, MB-R3/mbr5-anchors-ewtt-b-v22c, MB-R3/mbr5-anchors-ewtt-v22, MB-R3/mbr5-round5-v22, MB-R3/models-fill-v13, MB-R3/models-screen-v11, MB-R3/models-screen-v12b
- **Overall:** 76/78 (91%–99%) across 26 tasks; pass@1 97%
- **Outcomes:** 76 pass, 2 model fail, 0 budget noncompletion, 0 unscored
- **pass^3:** 24/26 tasks with ≥3 runs
- **Pass-any:** 26/26 tasks
- **Verified time:** median [IQR] 63s [39–90]
- **Tokens per run (in / out):** 336,803 / 9,853
- **Throughput per request (median [p10–p90]):** input n/a tok/s, output n/a tok/s; cached 92% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.394/run ($30.74 total)
- **Cost breakdown per run (list-price share):** uncached input 33 tok (0%), cache read 309,772 tok (16%), cache write 26,998 tok (34%), output 9,853 tok (50%), reasoning 2,144 tok (in output)
- **List-price check:** estimate $0.394/run vs native $0.394/run (+0%; reasoning inside output)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** Experiment × large, Experiment × medium, Experiment × small, Implement × medium, Implement × small, Operate × large, Operate × small, Orchestrate × medium, Research × medium, Research × small, Review and repair × medium, Understand and plan × small
- **Avoid it for:** Orchestrate × large

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 6 | 5/6 (44%–97%) | 56s | 412,821 / 17,880 |
| Experiment × large | 3 | 3/3 (44%–100%) | 67s | 211,534 / 7,076 |
| Experiment × medium | 3 | 3/3 (44%–100%) | 58s | 122,466 / 6,014 |
| Experiment × small | 3 | 3/3 (44%–100%) | 38s | 108,235 / 3,152 |
| Implement × medium | 18 | 18/18 (82%–100%) | 86s | 391,794 / 10,953 |
| Implement × small | 9 | 9/9 (70%–100%) | 61s | 108,082 / 6,161 |
| Operate × large | 3 | 3/3 (44%–100%) | 276s | 1,076,240 / 34,220 |
| Operate × small | 3 | 3/3 (44%–100%) | 27s | 106,343 / 1,864 |
| Orchestrate × large | 3 | 2/3 (21%–94%) | 318s | 1,557,164 / 33,858 |
| Orchestrate × medium | 3 | 3/3 (44%–100%) | 85s | 267,017 / 8,379 |
| Research × medium | 3 | 3/3 (44%–100%) | 39s | 173,649 / 3,288 |
| Research × small | 6 | 6/6 (61%–100%) | 35s | 125,011 / 2,874 |
| Review and repair × medium | 9 | 9/9 (70%–100%) | 89s | 286,966 / 8,087 |
| Understand and plan × small | 6 | 6/6 (61%–100%) | 48s | 261,325 / 4,178 |

## Public anchors

- **Raw (upstream-comparable):** 19/21 (71%–97%)
- **Adjusted:** 19/19 (83%–100%)

| Anchor | Runs | Raw pass |
|---|---:|---:|
| anchor-swepro-ansible | 3 | 3/3 |
| anchor-swepro-element-web | 3 | 3/3 |
| anchor-swepro-openlibrary | 3 | 3/3 |
| anchor-swepro-qutebrowser | 3 | 3/3 |
| anchor-swepro-tutanota | 3 | 1/3 |
| anchor-tb-fix-git | 3 | 3/3 |
| anchor-tb-nginx-request-logging | 3 | 3/3 |

Public anchors are scored only here, never in work-type routing. Raw is upstream-comparable; adjusted excludes failures confined to disclosed flagged behaviours (`anchor-overspecified`). Graded on the shared Colima VM (effective 2 GiB / 2 CPU cap). nginx base calibrates 2/8 natively vs 1/8 retained (admission holds). ansible and qutebrowser are admitted as `public-anchor-as-is`. element-web and tutanota: host-architecture-unavailable (amd64 verifiers under arm64 emulation exceed their frozen 300/330 s budget at 1 CPU; blocked pending the user's Rosetta decision; never graded on the Linux boxes).

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `wrong-domain-rule` | 2 | design-alethiometer-gear-mesh repeat 1 (MB-R3/models-screen-v11) |
| `unsupported-defect-claim` | 1 | orchestrate-sl-sim-phase-one repeat 1 (MB-R3/models-screen-v12b) |

## Quality panel

2 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Research × small: provisional (cloud, pooled across conditions)
- Research × small: most reliable (cloud, pooled across conditions)

## Caveats

- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
