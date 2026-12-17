# GPT 5.6 Sol scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `gpt-5.6-sol`
- **Deployment:** cloud
- **Harness:** Copilot CLI (native MXC route); parallel tools off (v≤29)
- **Conditions/epochs:** MB-R3/anchors-exception-v13, MB-R3/anchors-v13, MB-R3/mbr4-round4b-rerun-v19b, MB-R3/mbr4-round4b-v19, MB-R3/mbr4-round4c-cont-v21, MB-R3/mbr4-round4c-v20, MB-R3/mbr5-anchors-ewtt-b-v22c, MB-R3/mbr5-anchors-ewtt-v22, MB-R3/mbr5-round5-v22, MB-R3/models-fill-v13, MB-R3/models-screen-v11, MB-R3/models-screen-v12b
- **Overall:** 76/78 (91%–99%) across 26 tasks; pass@1 97%
- **Outcomes:** 76 pass, 2 model fail, 0 budget noncompletion, 0 unscored
- **pass^3:** 25/26 tasks with ≥3 runs
- **Pass-any:** 26/26 tasks
- **Verified time:** median [IQR] 91s [71–140]
- **Tokens per run (in / out):** 426,272 / 7,521
- **Throughput per request (median [p10–p90]):** input n/a tok/s, output n/a tok/s; cached 92% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.450/run ($35.08 total)
- **Cost breakdown per run (list-price share):** uncached input 35,800 tok (32%), cache read 390,472 tok (35%), cache write 0 tok (0%), output 7,521 tok (33%), reasoning 2,809 tok (in output)
- **List-price check:** estimate $0.450/run vs native $0.450/run (+0%; reasoning inside output)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** Design × medium, Experiment × large, Experiment × medium, Experiment × small, Implement × medium, Implement × small, Operate × large, Operate × small, Orchestrate × large, Orchestrate × medium, Research × medium, Research × small, Understand and plan × small
- **Avoid it for:** no work type with ≥2 runs below 67%

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 6 | 6/6 (61%–100%) | 133s | 307,067 / 10,321 |
| Experiment × large | 3 | 3/3 (44%–100%) | 126s | 1,308,914 / 8,465 |
| Experiment × medium | 3 | 3/3 (44%–100%) | 119s | 457,155 / 8,651 |
| Experiment × small | 3 | 3/3 (44%–100%) | 63s | 136,689 / 3,698 |
| Implement × medium | 18 | 18/18 (82%–100%) | 95s | 372,731 / 7,443 |
| Implement × small | 9 | 9/9 (70%–100%) | 72s | 220,360 / 5,596 |
| Operate × large | 3 | 3/3 (44%–100%) | 256s | 807,772 / 19,007 |
| Operate × small | 3 | 3/3 (44%–100%) | 36s | 127,957 / 1,777 |
| Orchestrate × large | 3 | 3/3 (44%–100%) | 235s | 1,099,506 / 18,247 |
| Orchestrate × medium | 3 | 3/3 (44%–100%) | 152s | 409,388 / 9,267 |
| Research × medium | 3 | 3/3 (44%–100%) | 50s | 155,520 / 3,319 |
| Research × small | 6 | 6/6 (61%–100%) | 72s | 212,970 / 3,660 |
| Review and repair × medium | 9 | 7/9 (45%–94%) | 118s | 460,374 / 8,590 |
| Understand and plan × small | 6 | 6/6 (61%–100%) | 85s | 630,755 / 3,962 |

## Public anchors

- **Raw (upstream-comparable):** 18/21 (65%–95%)
- **Adjusted:** 18/21 (65%–95%)

| Anchor | Runs | Raw pass |
|---|---:|---:|
| anchor-swepro-ansible | 3 | 3/3 |
| anchor-swepro-element-web | 3 | 3/3 |
| anchor-swepro-openlibrary | 3 | 3/3 |
| anchor-swepro-qutebrowser | 3 | 1/3 |
| anchor-swepro-tutanota | 3 | 3/3 |
| anchor-tb-fix-git | 3 | 2/3 |
| anchor-tb-nginx-request-logging | 3 | 3/3 |

Public anchors are scored only here, never in work-type routing. Raw is upstream-comparable; adjusted excludes failures confined to disclosed flagged behaviours (`anchor-overspecified`). Graded on the shared Colima VM (effective 2 GiB / 2 CPU cap). nginx base calibrates 2/8 natively vs 1/8 retained (admission holds). ansible and qutebrowser are admitted as `public-anchor-as-is`. element-web and tutanota: host-architecture-unavailable (amd64 verifiers under arm64 emulation exceed their frozen 300/330 s budget at 1 CPU; blocked pending the user's Rosetta decision; never graded on the Linux boxes).

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `unsupported-defect-claim` | 2 | review-conflict-predictor-v4 repeat 2 (MB-R3/models-fill-v13) |

## Quality panel

2 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Selection role in admission: co-audited which tasks were admitted, fixed or retired.
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
