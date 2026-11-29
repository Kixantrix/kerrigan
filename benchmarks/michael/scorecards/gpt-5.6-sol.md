# GPT 5.6 Sol scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, review-conflict-predictor-v3, yv-relevance-instrument-v2.

- **Model ID:** `gpt-5.6-sol`
- **Deployment:** cloud
- **Conditions/epochs:** MB-R3/anchors-exception-v13, MB-R3/anchors-v13, MB-R3/models-fill-v13, MB-R3/models-screen-v11, MB-R3/models-screen-v12b
- **Overall:** 61/64 (87%–98%) across 22 tasks; pass@1 95%
- **pass^3:** 19/21 tasks with ≥3 runs
- **Pass-any:** 22/22 tasks
- **Verified time:** median [IQR] 86s [59–140]
- **Tokens per run (in / out):** 433,686 / 7,703
- **Cost:** $0.453/run ($28.98 total)
- **Cost breakdown per run (list-price share):** uncached input 34,806 tok (31%), cache read 398,880 tok (35%), cache write 0 tok (0%), output 7,703 tok (34%), reasoning 2,908 tok (in output)
- **List-price check:** estimate $0.453/run vs native $0.453/run (+0%; reasoning inside output)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** Design × medium, Experiment × large, Experiment × medium, Experiment × small, Implement × medium, Implement × small, Operate × large, Operate × small, Orchestrate × large, Research × medium, Research × small, Understand and plan × small
- **Avoid it for:** Orchestrate × medium

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 6 | 6/6 (61%–100%) | 133s | 307,067 / 10,321 |
| Experiment × large | 3 | 3/3 (44%–100%) | 126s | 1,308,914 / 8,465 |
| Experiment × medium | 3 | 3/3 (44%–100%) | 127s | 491,817 / 8,390 |
| Experiment × small | 3 | 3/3 (44%–100%) | 63s | 136,689 / 3,698 |
| Implement × medium | 9 | 9/9 (70%–100%) | 91s | 411,724 / 7,698 |
| Implement × small | 9 | 9/9 (70%–100%) | 72s | 220,360 / 5,596 |
| Operate × large | 3 | 3/3 (44%–100%) | 256s | 807,772 / 19,007 |
| Operate × small | 3 | 3/3 (44%–100%) | 36s | 127,957 / 1,777 |
| Orchestrate × large | 3 | 3/3 (44%–100%) | 235s | 1,099,506 / 18,247 |
| Orchestrate × medium | 3 | 2/3 (21%–94%) | 110s | 347,320 / 8,694 |
| Research × medium | 3 | 3/3 (44%–100%) | 50s | 155,520 / 3,319 |
| Research × small | 4 | 4/4 (51%–100%) | 49s | 152,178 / 2,829 |
| Review and repair × medium | 9 | 7/9 (45%–94%) | 118s | 646,026 / 8,668 |
| Understand and plan × small | 3 | 3/3 (44%–100%) | 50s | 125,096 / 2,435 |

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

## Quality panel

3 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Selection role in admission: co-audited which tasks were admitted, fixed or retired.
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
