# GPT 5.6 Sol scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, research-serverless-cost-v2, review-conflict-predictor-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `gpt-5.6-sol`
- **Deployment:** cloud
- **Conditions/epochs:** MB-R3/anchors-exception-v13, MB-R3/anchors-v13, MB-R3/mbr4-round4b-rerun-v19b, MB-R3/mbr4-round4b-v19, MB-R3/models-fill-v13, MB-R3/models-screen-v11, MB-R3/models-screen-v12b
- **Overall:** 66/70 (86%–98%) across 24 tasks; pass@1 94%
- **pass^3:** 20/23 tasks with ≥3 runs
- **Pass-any:** 24/24 tasks
- **Verified time:** median [IQR] 90s [65–135]
- **Tokens per run (in / out):** 428,646 / 7,571
- **Cost:** $0.450/run ($31.47 total)
- **Cost breakdown per run (list-price share):** uncached input 35,178 tok (31%), cache read 393,468 tok (35%), cache write 0 tok (0%), output 7,571 tok (34%), reasoning 2,871 tok (in output)
- **List-price check:** estimate $0.450/run vs native $0.450/run (+0%; reasoning inside output)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** Design × medium, Experiment × large, Experiment × medium, Experiment × small, Implement × medium, Implement × small, Operate × large, Operate × small, Orchestrate × large, Research × medium, Understand and plan × small
- **Avoid it for:** Orchestrate × medium

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 6 | 6/6 (61%–100%) | 133s | 307,067 / 10,321 |
| Experiment × large | 3 | 3/3 (44%–100%) | 126s | 1,308,914 / 8,465 |
| Experiment × medium | 3 | 3/3 (44%–100%) | 119s | 457,155 / 8,651 |
| Experiment × small | 3 | 3/3 (44%–100%) | 63s | 136,689 / 3,698 |
| Implement × medium | 12 | 12/12 (76%–100%) | 90s | 355,482 / 7,306 |
| Implement × small | 9 | 9/9 (70%–100%) | 72s | 220,360 / 5,596 |
| Operate × large | 3 | 3/3 (44%–100%) | 256s | 807,772 / 19,007 |
| Operate × small | 3 | 3/3 (44%–100%) | 36s | 127,957 / 1,777 |
| Orchestrate × large | 3 | 3/3 (44%–100%) | 235s | 1,099,506 / 18,247 |
| Orchestrate × medium | 3 | 2/3 (21%–94%) | 110s | 347,320 / 8,694 |
| Research × medium | 3 | 3/3 (44%–100%) | 50s | 155,520 / 3,319 |
| Research × small | 4 | 3/4 (30%–95%) | 66s | 165,855 / 3,329 |
| Review and repair × medium | 9 | 7/9 (45%–94%) | 118s | 460,374 / 8,590 |
| Understand and plan × small | 6 | 6/6 (61%–100%) | 85s | 630,755 / 3,962 |

## Public anchors

- **Raw (upstream-comparable):** 12/15 (55%–93%)
- **Adjusted:** 12/15 (55%–93%)

| Anchor | Runs | Raw pass |
|---|---:|---:|
| anchor-swepro-ansible | 3 | 3/3 |
| anchor-swepro-openlibrary | 3 | 3/3 |
| anchor-swepro-qutebrowser | 3 | 1/3 |
| anchor-tb-fix-git | 3 | 2/3 |
| anchor-tb-nginx-request-logging | 3 | 3/3 |

Public anchors are scored only here, never in work-type routing. Raw is upstream-comparable; adjusted excludes failures confined to disclosed flagged behaviours (`anchor-overspecified`). Graded on the shared Colima VM (effective 2 GiB / 2 CPU cap). nginx base calibrates 2/8 natively vs 1/8 retained (admission holds). ansible and qutebrowser are admitted as `public-anchor-as-is`. element-web and tutanota: host-resource-unavailable (blocked pending user decision).

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `unsupported-defect-claim` | 3 | orchestrate-voice-integration-v5 repeat 3 (MB-R3/models-fill-v13) |
| `model-failure-unclassified` | 1 | research-serverless-cost-v3 repeat 2 (MB-R3/mbr4-round4b-rerun-v19b) |

## Quality panel

4 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Selection role in admission: co-audited which tasks were admitted, fixed or retired.
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
