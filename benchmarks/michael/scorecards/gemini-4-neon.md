# Gemini 4 Neon scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, review-conflict-predictor-v3, yv-relevance-instrument-v2.

- **Model ID:** `gemini-4-neon`
- **Deployment:** cloud
- **Conditions/epochs:** MB-R3/anchors-exception-v13, MB-R3/anchors-v13, MB-R3/models-fill-v13, MB-R3/models-screen-v11, MB-R3/models-screen-v12b
- **Overall:** 64/64 (94%–100%) across 22 tasks; pass@1 100%
- **pass^3:** 21/21 tasks with ≥3 runs
- **Pass-any:** 22/22 tasks
- **Verified time:** median [IQR] 158s [109–229]
- **Tokens per run (in / out):** 156,904 / 18,966
- **Cost:** $0.424/run ($27.15 total)
- **Cost breakdown per run (list-price share):** uncached input 40,744 tok (29%), cache read 116,161 tok (4%), cache write 0 tok (0%), output 18,966 tok (67%), reasoning 9,621 tok (in output)
- **List-price check:** estimate $0.424/run vs native $0.424/run (+0%; reasoning inside output)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** Design × medium, Experiment × large, Experiment × medium, Experiment × small, Implement × medium, Implement × small, Operate × large, Operate × small, Orchestrate × large, Orchestrate × medium, Research × medium, Research × small, Review and repair × medium, Understand and plan × small
- **Avoid it for:** no work type with ≥2 runs below 67%

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 6 | 6/6 (61%–100%) | 229s | 195,783 / 24,797 |
| Experiment × large | 3 | 3/3 (44%–100%) | 188s | 183,294 / 18,556 |
| Experiment × medium | 3 | 3/3 (44%–100%) | 153s | 126,276 / 14,884 |
| Experiment × small | 3 | 3/3 (44%–100%) | 100s | 106,761 / 9,057 |
| Implement × medium | 9 | 9/9 (70%–100%) | 209s | 146,917 / 18,538 |
| Implement × small | 9 | 9/9 (70%–100%) | 147s | 103,990 / 14,180 |
| Operate × large | 3 | 3/3 (44%–100%) | 302s | 199,370 / 35,332 |
| Operate × small | 3 | 3/3 (44%–100%) | 63s | 64,982 / 3,790 |
| Orchestrate × large | 3 | 3/3 (44%–100%) | 342s | 369,942 / 36,767 |
| Orchestrate × medium | 3 | 3/3 (44%–100%) | 168s | 96,739 / 16,218 |
| Research × medium | 3 | 3/3 (44%–100%) | 105s | 70,589 / 9,480 |
| Research × small | 4 | 4/4 (51%–100%) | 98s | 84,371 / 11,603 |
| Review and repair × medium | 9 | 9/9 (70%–100%) | 248s | 268,558 / 29,248 |
| Understand and plan × small | 3 | 3/3 (44%–100%) | 107s | 66,878 / 9,571 |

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

None observed in scored runs.

## Quality panel

0 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Selection role in admission: every admitted round-3 task required a passing Gemini 4 Neon blind solve, so the task set is filtered toward tasks it can solve.
- Admission blind-solve record (round 3, native): 23 passed, 0 failed; one VHS-v2 blind slot was a disclosed harness fault.
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
