# mb-split: Nano split across Strix Halo iGPU + R9700 (Crucible v0.63.0 mod)

- `mb-split-crucible-v0.63.0.patch`: `git diff v0.63.0` of the modified Crucible tree, including the new files. It opens with a diffstat; `git apply` skips that.
  - New files: `remote_experts.{h,hip}` (the gfx1201 expert TU, with the crucible namespace renamed so kernel stubs never merge) and `remote_wmma_trap.h`.
  - Changed files: hooks in `fused_decode.h`, `fused_mixture.h`, `decode_forward.h`, `forward.h` and `weights.h`, plus the gfx1201 TU in `CMakeLists.txt`.
- Build: `tools/cr_build.sh crsplit build` (strixfold-rocm, clang 24, cmake 3.31.6).
- Serve: `tools/cr_split.sh`, which bind-mounts the plugin into the stock v0.63.0 server image and sets `HIP_VISIBLE_DEVICES=1,0` so the iGPU is device 0.
- Environment variables:
  - `MB_SPLIT_LAYERS=0-18` (MoE groups, `N`, `a-b`, list, or `mtp`).
  - `MB_SPLIT_DEV`.
  - Debug: `MB_SPLIT_PROF` (timeline), `MB_SPLIT_SHADOW=1|2` (stock vs remote diffs), `MB_SPLIT_USE_LOCAL`, `MB_SPLIT_SDMA`, `MB_SPLIT_NO_EARLY`, `MB_SPLIT_SYNC`.
- Lossless check: `tools/greedy_cmp.py` (byte-equal against `receipts/greedy-stock.json`).
- Speed: `tools/split_bench.sh` and `conc_bench.py`.
- Profiling: `tools/cr_prof.sh` (rocprofv3) and `tools/prof_analyze.py`.
- Results and analysis: `specs/projects/hybrid-engine/experiments.md` ("Split engine build").
