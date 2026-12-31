# Round-5 vision packages: native calibration (2026-12-30)

Source: kixantrix-jubilant-waddle @032a142, imported into native-v31 @5ba1e99. That commit also brings in the browser grader
(e556ac1..d6f7a62) and kirkland-compose-adoption-v2 (42fa22b6, a dependency of 032a142's curriculum files). Packages and
curriculum files are byte-identical to 032a142.

| Task | Host | Base | Oracle | Status |
|---|---|---|---|---|
| voxel-ring-occlusion-v2 | ai-02 amd64 native (podman) | 5/7 fail | 7/7 pass | matches |
| airball-shared-switch | ai-02 amd64 native (podman, 256m) | 2/14 fail | 14/14 pass | matches |
| voxel-ring-occlusion-v2 | Mac arm64 native (Colima) | 5/7 fail | 7/7 pass | matches |
| airball-shared-switch | Mac arm64 native (Colima, 256m) | 0/14 fail | **5/14 fail** | **grader defect** |

Native arm64 browser defect: after the first scenario, every later probe returns `page.evaluate: Target page, context or
browser has been closed`. Stderr is empty. It reproduces at 256m, 512m and 1g memory, and at pids 256, so it is not a memory
or pid limit. Curriculum's arm64 calibration (`MBR5-airball-shared-switch-arm64-calibration.json`) ran **emulated** on an
amd64 host at 1g and passed, so the native arm64 path was untested. Handed back to curriculum. Native trials grade on ai-02
(amd64), which calibrates exactly.

Files: `ai02-amd64-native.json` (all four phases); `mac-arm64-native-voxel-ring-occlusion-v2.json` (full receipt).
