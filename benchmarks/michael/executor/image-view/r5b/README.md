# Vision round r5b: image vs no image (2026-12-31, condition `v31-image-view`)

**Setup**
- Harness: native-v31 @158692a0 on Strix ai-02. Safety proof `mbr7-v31r5j-safety` (sha256 `8664da66...`, 37 tasks, both
  airball browser tasks calibrated exactly).
- Image condition: the broker `view_image` op returns the declared image as tool-result image content. BYOK vision is declared
  (`max_prompt_images` 8).
- No-image condition (`--no-images`): the op is not offered. The images remain on disk as files.
- Stock Copilot CLI shows images through its built-in view tool; ours goes through a broker op. That difference is disclosed.
- Models:
  - Glimmer: Paiton `--vision` on the R9700, 240 W, medium effort. Vision costs KV: 1,314,075 → 780,605 tokens.
  - Nano: Crucible 0.63.0 on the iGPU (vision on), high effort.
- Scheduling: both models co-ran. Each model ran an image and a no-image cohort concurrently, each cohort with N=2 workers over
  its own shared queue of the same 3 tasks. One repeat per cell.

**Per-trial results** (score = rows passed / total; "action budget" = stopped at the 128-action budget, then graded on its
collected partial source):

| Task | Glimmer, image | Glimmer, no image | Nano, image | Nano, no image |
|---|---|---|---|---|
| airball-shared-switch | fail 11/14 | fail 8/14 | **pass 14/14** | 2/14, action budget |
| airball-connect-previs | fail 9/14 | 0/14, action budget | fail 12/14 | 0/14, action budget |
| voxel-ring-occlusion-v2 | fail 5/7 | fail 5/7 | fail 5/7 | fail 5/7 |

**Image-only rows** (rows the curriculum control proves cannot pass without the image) passed:

| Task | Glimmer, image | Glimmer, no image | Nano, image | Nano, no image |
|---|---|---|---|---|
| airball-shared-switch (4) | 3 | 0 | 4 | 0 |
| airball-connect-previs (12) | 8 | 0 | 10 | 0 |
| voxel-ring-occlusion-v2 (2) | 1 | 0 | 1 | 1 |

Image views per image trial (receipts `image-view-*.json`): shared-switch 6 for both models; connect-previs 8 for both;
voxel-v2 2 (Glimmer) and 1 (Nano).

**Earlier attempts, preserved** (root `mbr7-v31r5-*`, source e8da2e49/d36aa46a):
- Nano image a1: harness overflow (fixed d36aa46a).
- Nano image a2: harness stop on an undeclared `view_image` path (fixed 158692a0).
- Nano no-image a1 on e8da2e49: 5/7.
- Glimmer voxel-v2 pair on d36aa46a: image 3/7, no image 5/7.

Files:
- `per-row.md`: every row × condition.
- `trials.jsonl`: per-trial status, score, stop and image views.
- `proxylog-*.jsonl.gz`: request timing and usage only.

Failure attribution (Mac judge panel) is pending.
