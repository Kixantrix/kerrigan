# GPT 6.2 Sol scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `gpt-6.2-sol`
- **Deployment:** cloud
- **Harness:** Copilot CLI (native MXC route); parallel tools off (v≤29)
- **Conditions/epochs:** MB-R3/anchors-exception-rerun-v13d, MB-R3/anchors-exception-v13, MB-R3/anchors-v13, MB-R3/mbr4-round4b-rerun-v19b, MB-R3/mbr4-round4b-v19, MB-R3/mbr4-round4c-cont-v21, MB-R3/mbr4-round4c-v20, MB-R3/mbr5-anchors-ewtt-b-v22c, MB-R3/mbr5-anchors-ewtt-v22, MB-R3/mbr5-round5-v22, MB-R3/models-fill-v13, MB-R3/models-screen-v11, MB-R3/models-screen-v12b
- **Overall:** 77/78 (93%–100%) across 26 tasks; pass@1 99%
- **Outcomes:** 77 pass, 1 model fail, 0 budget noncompletion, 0 unscored
- **pass^3:** 25/26 tasks with ≥3 runs
- **Pass-any:** 26/26 tasks
- **Verified time:** median [IQR] 98s [64–142]
- **Tokens per run (in / out):** 646,959 / 7,046
- **Throughput per request (median [p10–p90]):** input n/a tok/s, output n/a tok/s; cached 96% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.199/run ($15.51 total)
- **Cost breakdown per run (list-price share):** uncached input 101 tok (0%), cache read 620,380 tok (31%), cache write 26,478 tok (33%), output 7,046 tok (35%), reasoning 862 tok (in output)
- **List-price check:** estimate $0.199/run vs native $0.199/run (+0%; reasoning inside output)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** Design × medium, Experiment × large, Experiment × medium, Experiment × small, Implement × medium, Implement × small, Operate × large, Operate × small, Orchestrate × large, Orchestrate × medium, Research × medium, Review and repair × medium, Understand and plan × small
- **Avoid it for:** no work type with ≥2 runs below 67%

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 6 | 6/6 (61%–100%) | 101s | 260,432 / 7,215 |
| Experiment × large | 3 | 3/3 (44%–100%) | 138s | 1,349,264 / 8,321 |
| Experiment × medium | 3 | 3/3 (44%–100%) | 82s | 328,946 / 5,099 |
| Experiment × small | 3 | 3/3 (44%–100%) | 57s | 173,342 / 3,234 |
| Implement × medium | 18 | 18/18 (82%–100%) | 102s | 701,256 / 8,594 |
| Implement × small | 9 | 9/9 (70%–100%) | 96s | 543,937 / 5,057 |
| Operate × large | 3 | 3/3 (44%–100%) | 288s | 871,011 / 23,122 |
| Operate × small | 3 | 3/3 (44%–100%) | 35s | 138,942 / 1,223 |
| Orchestrate × large | 3 | 3/3 (44%–100%) | 288s | 1,807,651 / 18,784 |
| Orchestrate × medium | 3 | 3/3 (44%–100%) | 135s | 525,382 / 7,530 |
| Research × medium | 3 | 3/3 (44%–100%) | 56s | 249,309 / 2,279 |
| Research × small | 6 | 5/6 (44%–97%) | 58s | 223,039 / 2,431 |
| Review and repair × medium | 9 | 9/9 (70%–100%) | 103s | 659,211 / 7,145 |
| Understand and plan × small | 6 | 6/6 (61%–100%) | 85s | 1,296,579 / 3,077 |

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
| `model-failure-unclassified` | 1 | research-serverless-cost-v4 repeat 2 (MB-R3/mbr5-round5-v22) |

## Quality panel

1 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
