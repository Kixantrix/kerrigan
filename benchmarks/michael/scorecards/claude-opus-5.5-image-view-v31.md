# Claude Opus 5.5 (Copilot CLI native, view_image on, image tasks only; v31 Mac harness, 2 repeats) scorecard

Generated from verified ledgers by `python -m benchmarks.michael.scorecards.generate`; do not hand-edit.

Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

- **Model ID:** `claude-opus-5.5-image-view-v31`
- **Deployment:** cloud
- **Harness:** Copilot CLI (native MXC route, view_image on); parallel tools on (v31, CLI default)
- **Conditions/epochs:** MB-R3/cloud-v31r54-img, MB-R3/cloud-v31r56-img
- **Overall:** 4/6 (30%–90%) across 3 tasks; pass@1 67%
- **Outcomes:** 4 pass, 2 model fail, 0 budget noncompletion, 0 unscored
- **pass^3:** not yet (fewer than 3 runs per task)
- **Pass-any:** 2/3 tasks
- **Verified time:** median [IQR] 178s [143–202]
- **Tokens per run (in / out):** 817,907 / 27,418
- **Throughput per request (median [p10–p90]):** input n/a tok/s, output n/a tok/s; cached 92% of prompt tokens; TTFT n/a (n/a where the runtime does not report it)
- **Cost:** $1.040/run ($6.24 total)
- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)
- **Use it for:** no work type with ≥3 runs at ≥90% yet
- **Avoid it for:** Review and repair × medium

## By work type

| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |
|---|---:|---|---:|---:|
| Design × medium | 2 | 2/2 (34%–100%) | 129s | 385,696 / 13,900 |
| Review and repair × large | 2 | 2/2 (34%–100%) | 204s | 723,298 / 24,900 |
| Review and repair × medium | 2 | 0/2 (0%–66%) | — | 1,344,728 / 43,454 |

## Failure patterns

| Pattern | Count | Example |
|---|---:|---|
| `model-failure-unclassified` | 2 | voxel-ring-occlusion-v3 repeat 1 (MB-R3/cloud-v31r54-img) |

## Quality panel

2 scored failure(s); each was attributed by two independent auditors from other model families, deterministic evidence first. Only model-attributed failures are scored; harness/environment faults are listed under caveats and rerun as disclosed attempts.

## Routing picks

- Not currently a pick in any work type.

## Caveats

- Image-task epoch v31 (r54/r56): native cloud runs of the 3 image tasks only (airball-connect-previs-v2, voxel-ring-occlusion-v3, airball-shared-switch-v4) with the CLI's view_image tool on, harness host Mac (safety proofs mbr7-v31r54-mac-safety / mbr7-v31r56-mac-safety, grader r5.3 / r5.6). 2 repeats per task, one root per repeat (logical repeatIndex bound in admission.json). switch-v2 slots from r54 are superseded by native switch-v4 reruns (coordinator ruling B); the v2 outputs are kept. Not pooled with text-task rows.
- Every run is a fresh session; repeats share tasks, so intervals are descriptive.
