# GPT 6.2 Astra scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `gpt-6.2-astra`
- **Deployment:** cloud
- **Harness:** Copilot CLI (native MXC route); parallel tools off (v≤29)
- **Conditions/epochs:** MB-R3/anchors-exception-v13, MB-R3/anchors-v13, MB-R3/mbr4-round4b-rerun-v19b, MB-R3/mbr4-round4b-v19, MB-R3/mbr4-round4c-cont-v21, MB-R3/mbr4-round4c-v20, MB-R3/mbr5-anchors-ewtt-b-v22c, MB-R3/mbr5-anchors-ewtt-v22, MB-R3/mbr5-round5-v22, MB-R3/models-fill-v13, MB-R3/models-screen-v11, MB-R3/models-screen-v12b
- **Overall:** 78/78 (95%–100%) across 26 tasks; pass@1 100%
- **Outcomes:** 78 pass, 0 model fail, 0 budget noncompletion, 0 unscored
- **pass^3:** 26/26 tasks with ≥3 runs
- **Pass-any:** 26/26 tasks
- **Verified time:** median [IQR] 74s [54–106]
- **Tokens per run (in / out):** 259,342 / 4,162
- **Throughput per request (median [p10–p90]):** input n/a tok/s, output n/a tok/s; cached 93% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $0.441/run ($34.40 total)
- **Cost breakdown per run (list-price share):** uncached input 60 tok (0%), cache read 241,534 tok (22%), cache write 17,747 tok (40%), output 4,162 tok (38%), reasoning 101 tok (in output)
- **List-price check:** estimate $0.441/run vs native $0.441/run (+0%; reasoning inside output)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** Design × medium, Experiment × large, Experiment × medium, Experiment × small, Implement × medium, Implement × small, Operate × large, Operate × small, Orchestrate × large, Orchestrate × medium, Research × medium, Research × small, Review and repair × medium, Understand and plan × small
- **Avoid it for:** no work type with ≥2 runs below 67%

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 6 | 6/6 (61%–100%) | 86s | 171,203 / 5,232 |
| Experiment × large | 3 | 3/3 (44%–100%) | 76s | 246,109 / 3,762 |
| Experiment × medium | 3 | 3/3 (44%–100%) | 74s | 230,322 / 3,026 |
| Experiment × small | 3 | 3/3 (44%–100%) | 43s | 96,926 / 1,702 |
| Implement × medium | 18 | 18/18 (82%–100%) | 76s | 354,563 / 6,024 |
| Implement × small | 9 | 9/9 (70%–100%) | 51s | 110,168 / 3,074 |
| Operate × large | 3 | 3/3 (44%–100%) | 161s | 481,134 / 9,323 |
| Operate × small | 3 | 3/3 (44%–100%) | 36s | 81,868 / 801 |
| Orchestrate × large | 3 | 3/3 (44%–100%) | 207s | 977,750 / 12,537 |
| Orchestrate × medium | 3 | 3/3 (44%–100%) | 108s | 209,628 / 4,547 |
| Research × medium | 3 | 3/3 (44%–100%) | 48s | 137,488 / 1,602 |
| Research × small | 6 | 6/6 (61%–100%) | 50s | 141,987 / 1,557 |
| Review and repair × medium | 9 | 9/9 (70%–100%) | 74s | 283,018 / 2,993 |
| Understand and plan × small | 6 | 6/6 (61%–100%) | 60s | 174,172 / 1,497 |

## Public anchors

- **Raw (upstream-comparable):** 20/21 (77%–99%)
- **Adjusted:** 20/20 (84%–100%)

| Anchor | Runs | Raw pass |
|---|---:|---:|
| anchor-swepro-ansible | 3 | 3/3 |
| anchor-swepro-element-web | 3 | 3/3 |
| anchor-swepro-openlibrary | 3 | 3/3 |
| anchor-swepro-qutebrowser | 3 | 3/3 |
| anchor-swepro-tutanota | 3 | 2/3 |
| anchor-tb-fix-git | 3 | 3/3 |
| anchor-tb-nginx-request-logging | 3 | 3/3 |

Public anchors are scored only here, never in work-type routing. Raw is upstream-comparable; adjusted excludes failures confined to disclosed flagged behaviours (`anchor-overspecified`). Graded on the shared Colima VM (effective 2 GiB / 2 CPU cap). nginx base calibrates 2/8 natively vs 1/8 retained (admission holds). ansible and qutebrowser are admitted as `public-anchor-as-is`. element-web and tutanota: host-architecture-unavailable (amd64 verifiers under arm64 emulation exceed their frozen 300/330 s budget at 1 CPU; blocked pending the user's Rosetta decision; never graded on the Linux boxes).

## Failure patterns

None observed in scored runs.

## Quality panel

0 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Design × medium: provisional (cloud, pooled across conditions)
- Design × medium: most reliable (cloud, pooled across conditions)

## Caveats

- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
