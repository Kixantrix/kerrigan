# Nano effort experiment: low vs high, N=4 full-26 (2026-12-30/31)

Model: nemochonk-nano-95b-a7b-preview on Crucible v0.63.0 (ai-02 iGPU, `--streams 4`, ctx 262144).

| Run | Harness | Scheduling | Effort sent / rendered | Pass | Wall | Output tokens | Decode tok/s per stream (median) |
|---|---|---|---|---|---|---|---|
| `mbr3-byok-v30-nano-crucible-high-n4` | Mac v30 (co-ran with Glimmer) | pre-split lanes | high / high | 25/26 | 101 min | 850,175 | 39.7 |
| `mbr7-v31-nano-crucible-low-n4` | Strix ai-02 v31 | pre-split lanes | low / low | 21/26 | 82.7 min | 662,699 | 42.9 |
| `mbr7-v31-nano-crucible-medium-n4` | Strix ai-02 v31 | shared queue, longest-first | medium / **high** | 24/26 | 94.1 min | 791,534 | 39.0 |

Notes:
- Crucible renders `medium` the same as `high` for this model (see `nano-effort-rendering-probe.json`). The model card defines
  only low/high/max. The medium-labeled run is therefore a **high run on the same harness as low**: same host, epoch and
  co-location. It is the clean low-vs-high comparison.
- Wall time compares only within the Strix v31 host (parity rule). The Mac v30 row is cited for pass rate and tokens only.
- Queue vs lanes: high-v31 active time summed over 4 workers is 93 min against 94.1 min wall (near-perfect packing). Low's
  pre-split lanes: 74.6 min against 82.7 min (~8 min imbalance).
- Failure attribution (paced Mac judge panel, sealed source 9df5593):
  - Low: sl-sim, voice-v6, plan-dashboard-v2 and review-conflict-v4 are model-caused. gear-mesh is unresolved: the judges split,
    after one judge hit its action budget (attempt preserved).
  - High-v31: review-conflict-v4 and plan-dashboard-v2 are model-caused.

Per task (status, output tokens, active seconds):

| Task | Low (v31) | High (v31) | High (Mac v30) |
|---|---|---|---|
| design-alethiometer-gear-mesh | fail 85,082 / 2385 s | pass 113,769 / 3225 s | pass 79,705 |
| vhs-room-registry-sync-v2 | pass 64,336 / 1840 s | pass 73,575 / 2021 s | pass 85,172 |
| orchestrate-sl-sim-phase-one | fail 71,997 / 1999 s | pass 58,808 / 1615 s | pass 62,709 |
| review-conflict-predictor-v4 | fail 71,970 / 2042 s | fail 52,878 / 1491 s | pass 72,811 |
| foal-meadow-regression-review-v3 | pass 52,954 / 1579 s | pass 47,059 / 1423 s | pass 59,380 |
| orchestrate-voice-integration-v6 | fail 37,476 / 1099 s | pass 41,584 / 1252 s | pass 47,308 |
| kirkland-compose-adoption | pass 20,674 / 557 s | pass 38,063 / 1038 s | pass 32,939 |
| kerrigan-plan-conflict-queue-v4 | pass 54,661 / 1371 s | pass 37,789 / 1051 s | pass 59,722 |
| validator | pass 16,512 / 436 s | pass 34,673 / 927 s | pass 28,277 |
| plan-dashboard-waves-v2 | fail 4,433 / 136 s | fail 32,461 / 919 s | fail 20,200 |
| sl-possession-model-v4 | pass 17,914 / 550 s | pass 29,442 / 849 s | pass 41,047 |
| yv-relevance-instrument-v5 | pass 16,473 / 373 s | pass 26,619 / 757 s | pass 34,846 |
| voxel-tuning-swipe | pass 13,202 / 271 s | pass 24,824 / 668 s | pass 25,344 |
| emv-thumbnails-gallery-v3 | pass 16,178 / 387 s | pass 23,171 / 614 s | pass 19,151 |
| status | pass 13,257 / 371 s | pass 21,087 / 558 s | pass 22,911 |
| plan-pa-wave2-ownership | pass 16,522 / 387 s | pass 17,879 / 567 s | pass 15,147 |
| design-alethiometer-case-v4 | pass 13,522 / 321 s | pass 17,877 / 482 s | pass 23,188 |
| te-baseline-eval | pass 20,069 / 579 s | pass 16,123 / 478 s | pass 25,781 |
| research-serverless-cost-v4 | pass 15,608 / 378 s | pass 12,751 / 371 s | pass 18,011 |
| research-admin-auth-choice | pass 7,040 / 130 s | pass 12,620 / 328 s | pass 8,708 |
| grouping | pass 6,088 / 81 s | pass 11,998 / 351 s | pass 15,160 |
| ga2-palette-conformance-v4 | pass 7,014 / 194 s | pass 11,957 / 338 s | pass 17,546 |
| cs-mismatch-stage-authority-v2 | pass 3,931 / 86 s | pass 11,562 / 328 s | pass 12,720 |
| research-cs-speech-stack-v4 | pass 7,945 / 198 s | pass 10,361 / 299 s | pass 10,474 |
| sr-temporal-assay | pass 6,324 / 115 s | pass 8,962 / 237 s | pass 7,992 |
| selfhost-redeploy-state | pass 1,517 / 39 s | pass 3,642 / 116 s | pass 3,926 |

Pass only at high (same harness): design-alethiometer-gear-mesh, orchestrate-sl-sim-phase-one, orchestrate-voice-integration-v6. Nothing passes only at low.
High-v31 fails review-conflict-predictor-v4, which high on the Mac passed. Single repeats, so per-task flips are expected noise.
