# GPT 6.2 Sol scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, review-conflict-predictor-v3, yv-relevance-instrument-v2.

- **Model ID:** `gpt-6.2-sol`
- **Deployment:** cloud
- **Conditions/epochs:** MB-R3/anchors-exception-rerun-v13d, MB-R3/anchors-exception-v13, MB-R3/anchors-v13, MB-R3/models-fill-v13, MB-R3/models-screen-v11, MB-R3/models-screen-v12b
- **Overall:** 61/64 (87%–98%) across 22 tasks; pass@1 95%
- **pass^3:** 20/21 tasks with ≥3 runs
- **Pass-any:** 21/22 tasks
- **Verified time:** median [IQR] 96s [60–126]
- **Tokens per run (in / out):** 555,725 / 7,019
- **Cost:** $0.188/run ($12.01 total)
- **Cost breakdown per run (list-price share):** uncached input 95 tok (0%), cache read 529,895 tok (28%), cache write 25,735 tok (34%), output 7,019 tok (37%), reasoning 956 tok (in output)
- **List-price check:** estimate $0.188/run vs native $0.188/run (+0%; reasoning inside output)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** Design × medium, Experiment × large, Experiment × medium, Experiment × small, Implement × medium, Implement × small, Operate × large, Operate × small, Orchestrate × large, Research × medium, Research × small, Review and repair × medium, Understand and plan × small
- **Avoid it for:** Orchestrate × medium

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 6 | 6/6 (61%–100%) | 101s | 260,432 / 7,215 |
| Experiment × large | 3 | 3/3 (44%–100%) | 138s | 1,349,264 / 8,321 |
| Experiment × medium | 3 | 3/3 (44%–100%) | 98s | 387,694 / 6,251 |
| Experiment × small | 3 | 3/3 (44%–100%) | 57s | 173,342 / 3,234 |
| Implement × medium | 9 | 9/9 (70%–100%) | 113s | 673,763 / 8,380 |
| Implement × small | 9 | 9/9 (70%–100%) | 96s | 543,937 / 5,057 |
| Operate × large | 3 | 3/3 (44%–100%) | 288s | 871,011 / 23,122 |
| Operate × small | 3 | 3/3 (44%–100%) | 35s | 138,942 / 1,223 |
| Orchestrate × large | 3 | 3/3 (44%–100%) | 288s | 1,807,651 / 18,784 |
| Orchestrate × medium | 3 | 0/3 (0%–56%) | — | 609,477 / 9,571 |
| Research × medium | 3 | 3/3 (44%–100%) | 56s | 249,309 / 2,279 |
| Research × small | 4 | 4/4 (51%–100%) | 56s | 263,935 / 3,178 |
| Review and repair × medium | 9 | 9/9 (70%–100%) | 99s | 531,970 / 5,498 |
| Understand and plan × small | 3 | 3/3 (44%–100%) | 38s | 146,989 / 1,484 |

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
| `unsupported-defect-claim` | 3 | orchestrate-voice-integration-v5 repeat 1 (MB-R3/models-screen-v12b) |

## Quality panel

3 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
