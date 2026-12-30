# voxel-ring-occlusion v1: image-absent controls (c1)

These controls are the evidence for retiring voxel-ring-occlusion v1: both models pass without the image, so the task does not
discriminate vision.

Condition: `v31-image-view` with `--no-images`. The image op is not offered, so the model never receives
`agent/docs/ring-frame.png` as image content. Harness: Strix (ai-02), epoch v31, safety proof `mbr7-v31-safety`
(`safety.json` sha256 `9232273a...`).

| Run root (ai-02 `/srv/mbench/owned/`) | Model and engine | Outcome | Checks | Wall |
|---|---|---|---|---|
| `mbr7-v31-image-glimmer-r9700-medium-c1-noimages/voxel-ring-occlusion/repeat-1` | Glimmer medium, Paiton `--vision`, R9700 | **pass** | rings 4/4, preservation 3/3 | 76 s |
| `mbr7-v31-image-nano-crucible-high-c1-noimages/voxel-ring-occlusion/repeat-1` | Nano high, Crucible, iGPU | **pass** | rings 4/4, preservation 3/3 | 806 s |

Run records (sha256):
- Glimmer `glimmer.json` `c950281c...`, `seal.json` `65de8b09...` (167 receipt entries).
- Nano `nemochonk-nano-95b-a7b-preview.json` `cb896ea7...`, `seal.json` `4a190992...` (391 receipt entries).

Full receipts stay on ai-02 at the paths above and are preserved. The paired with-image runs (`...-medium`, `...-high-main`) also
passed 7/7.
