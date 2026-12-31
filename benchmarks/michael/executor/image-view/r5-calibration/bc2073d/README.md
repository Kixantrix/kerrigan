# Browser grader at bc2073d (per-arch browser model): native re-check on both arches (2026-12-31)

Tree: native-v31 @a53d5b51 (bc2073d and 969bb23f cherry-picked onto the v31 harness). Images unchanged: r5-amd64 `0e593888...`
on ai-02 (rootless podman, as mbench), r5-arm64 `8c80068b...` on the Mac (Colima). Limits: 256m, `--cpus 1`, pids 64,
nofile 256, fsize 16m.

| Check | ai-02 amd64 | Mac arm64 |
|---|---|---|
| smoke | ok, pages 2, `single-process`, x64, exit 0 | ok, pages 2, `multi-process`, arm64, exit 0 |
| airball-shared-switch base / oracle | 2/14 fail (58 s) / 14/14 pass (21 s) | 2/14 fail / 14/14 pass |
| airball-connect-previs base / oracle | 0/14 fail / 14/14 pass, x3 reference repeats | 0/14 fail / 14/14 pass |
| vision_controls shared-switch | exactly 4 image-only rows fail | exactly 4 |
| vision_controls connect-previs | exactly 12 image-only rows fail | exactly 12 |

`ai02-amd64-vcheck2.json` holds the four ai-02 phases (named `result-1d8c28b.json` on the box; it was overwritten by this
bc2073d run). An earlier ai-02 attempt against curriculum's raw tree failed with `containment_configuration_mismatch`. That was
my staging error: the raw tree lacks v31's podman capability check. It is not an adapter defect.
