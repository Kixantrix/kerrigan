# R9700 campaign (December 29-30, 2026): engines, weights and microbench evidence

Exploratory tune-mode evidence on ai-02 (Strix Halo iGPU gfx1151 + Radeon AI PRO R9700 gfx1201). Not scored, never pooled.
Reusable as the hybrid-engine baseline: every engine, commit, weight hash and prompt is pinned here.

## Engines and weights

| Lane | Engine | Pin | Weights (pinned) |
|---|---|---|---|
| Glimmer, R9700 | Paiton (vLLM 0.33 + paiton plugin, ROCm 10) | image `ghcr.io/eliovp/paiton-vllm-plugin@sha256:0957f6ed...6119` (release `muse-glimmer-1.5-30b-rocm10-vllm033-20261228-r2`, repo tag 3244a73) | `EliovpAI/Muse-Glimmer-1.5-30B-W3A8-Paiton-RDNA4` snapshot `ce433403` (r2), drafter `...-DFlash2-W4A8-Paiton-RDNA4` snapshot `2853afb8` (r1) |
| Glimmer, R9700 (reference) | llama.cpp master `2bbde6cd1` HIP, gfx1151+gfx1201 build in `localhost/strixfold-rocm` | `build_hip2.sh` | `meta-models/Muse-Glimmer-1.5-30B-GGUF@916bf4e6`: Q4_K `ded20b3b...` + DFlash-2 `f60ab6de...` |
| Flash-Next, iGPU (alt) | Crucible v0.63.0 (same image) | `cr_fn.sh` | `turboderp/Qwen3.8-Flash-Next-exl3@55a732e0` 4.05 bpw |
| Glimmer, Mac (M5 Max) | Splash 1.9.3 (winner); oMLX, muse-inference, llama.cpp b13810 compared | `mac-glimmer/` | `meta-models/Muse-Glimmer-1.5-30B-GGUF` INT4 + DFlash-2 (Splash, llama.cpp); MLX 4-bit `@1b47fc5b` (oMLX, muse) |
| Nano, iGPU | Crucible `ghcr.io/jaedync/crucible-strix-halo:v0.63.0@sha256:f56b6e3a...a700` | `cr_serve.sh` (HIP device 1, `--ctx 262144 --streams 4`, Mistral sampling) | `mistralai/NemoChonk-Nano-95B-A7B-Preview@001e8a39` (sizes verified) + `jaedynch/NemoChonk-Nano-95B-A7B-EXL3-full-k54@5ee92c6a` (SHA256SUMS OK) |

Disclosed deviation: Paiton's release guard refuses any visible non-R9700 render node, but ROCm 10 HIP in its image only initialises on
our kernel when every kfd GPU's render node is present. `paiton_wrap.py` narrows only the guard to the R9700 node and pins vLLM with
`HIP_VISIBLE_DEVICES=0`; nothing else in the release changes. Paiton's weights are its own W3A8 quantisation of Meta's BF16 model, not
Meta's QAD INT4.

## Prompts

`gl_bench.py` / `pa_bench.py` / `gen_bench.py` (code: LRU cache module + tests; prose: 600-word lighthouse story; 8K/32K seeded word
filler), `short_conc.py` (four short prompts, 512 tokens, N concurrent), `ctx_conc.py` (per-stream seeded ~N-token prefix, cold turn then
a follow-up of +1.3K new tokens on the same prefix, 256 output tokens, greedy), `lane_bench.py` (interference; R9700 power sweep with
4 Hz hwmon sampling), `context_depth_probe.py` (repo, depth gates; `--effort`).

## Results (see the JSON files for every number)

- Glimmer engine sweep (`gl-sweep.jsonl`, llama.cpp): HIP+DFlash-2 110 code / 64 prose tok/s, 1,246 tok/s 8K prefill; HIP no draft 34;
  Vulkan+DFlash-2 88 / 34. Paiton 3-bit: 271 code / 118 prose greedy, 3,520 tok/s 8K prefill.
- Depth: llama.cpp and Paiton both scored 0/8 retrieval at 120K with the default xhigh effort because every token went to reasoning
  (8,192 max, finish=length): a probe artefact. Paiton at medium: 8/8, 2,443 tok/s prefill at depth. Nano (Crucible) at 240K, low: 8/8,
  2,522 tok/s.
- R9700 power (`lane-power2.json`, Paiton, greedy, 3 repeats): 300/270/240/210 W cap -> code 271/268/264/256 tok/s, 1.10/1.00/0.90/0.80
  J/token, junction 82/76/72/68 C; 8K prefill 3,521/3,409/3,270/3,038. Driver minimum cap is 210 W. User default: 240 W.
- Context x concurrency (`ctx-*.jsonl`, `nano-ctx-conc.jsonl`) and short-prompt concurrency (`short-conc.jsonl`, `nano-short-conc.jsonl`).
- Interference (`lane-interference*.json`): Glimmer (R9700) with Flash-Next or Nano (iGPU) on the same box: no material slowdown either way.

## Later results (December 30)

### Copilot CLI BYOK v30, tune mode (8 tasks, `controllers/local_tasks_sweep8.json`) and confirm (full 26)

Summarised per attempt in `byok-results.json` (`extract_byok.py` over the run roots). Effort is injected by `effort_proxy.py` (the CLI's
BYOK path sends none; disclosed). Every fail is model-attributed by both judges unless noted.

| Model / engine | Effort | Pass | Median pass s | Note |
|---|---|---|---|---|
| Glimmer, R9700 Paiton 240 W | low | 8/8 | 24 | |
| Glimmer, R9700 Paiton 240 W | medium | 8/8 | 38 | |
| Glimmer, R9700 Paiton, 4 agents at once | low | 8/8 | 38 | 111 s wall for all 8 (`controllers/sweep8_n4_*.json`) |
| **Glimmer, R9700 Paiton 240 W, full 26** | low | **23/26 (88%)** | 26 | fails: gear-mesh, serverless-cost-v4, review-conflict-predictor-v4 |
| Nano, iGPU Crucible | low | 8/8 | 165 | |
| Nano, iGPU Crucible | high | 8/8 | 197 | |
| Flash-Next, iGPU Crucible EXL3 | default | 4/8 | 151 | 3 model fails + vhs harness-ungraded |
| Glimmer, Mac Splash | low | 6/8 | 30 | plan-pa-wave2, research-cs model fails |
| Glimmer, Mac Splash | medium | 8/8 | 49 | |

References on the same 8: Flash-Next Halogen BYOK 8/8, median 189 s; Qwen4 MTPLX 6/8, median 93 s (bench-client harness, not BYOK).
The `-harness-a1` Mac roots are first attempts that stopped before any task (harness; preserved, not results).

### Mac Glimmer bake-off (M5 Max, `mac-glimmer/bench-*.jsonl`, warm repeat)

| Engine | Code tok/s | Prose tok/s | 8K prefill tok/s | 128K follow-up TTFT |
|---|---|---|---|---|
| Splash 1.9.3 | 175 | 66 | 1,265 | 2.4 s |
| oMLX | 90 | 36 | 1,155 | |
| muse-inference | 71 | 34 | 870 | |
| llama.cpp b13810 Metal (reference) | 54 | 25 | 515 | |

`local.qwen4-mtplx` was stopped for the window and restored; warm recheck 181 tok/s (`pcie-and-restore-checks.json`).

### Flash-Next on Crucible (iGPU) and the iGPU+R9700 hybrid (lane B)

- Crucible EXL3: 105 code / 61 prose tok/s, ~2,000 tok/s prefill; short N=1/4 101/123 tok/s aggregate (`cr-fn-*.jsonl`). Faster than
  Halogen in microbench, but the 8-task regressed (4/8 vs 8/8).
- llama.cpp multi-device (`hy_sweep.sh`, `hy-sweep.jsonl`): iGPU-only and dense-on-R9700/experts-on-iGPU both ~25 tok/s; the Lucebox
  MTP GGUF fails to load. Not competitive.
- Radiance (ships gfx1151 + gfx1201 kernels) was not tried: its one-card Flash-Next mode copies pooled experts over PCIe every prefill
  step, and the R9700 host link here is Gen4 x4, measured 7.2 GB/s H2D / 7.0 GB/s D2H (`pcie-and-restore-checks.json`). A 113 GiB pack
  conversion was not worth it at that bandwidth.

### Disclosed conditions

- ai-02 shared with an owner-directed NPU benchmark 07:36:00-09:42:43Z (no GPU; `ai02-overlap.log`). Overlapped: Nano-high tasks 4-8,
  Glimmer full-26, Crucible Flash-Next 8-task. Only Nano-high vhs-room-registry-sync-v2 spans the 08:02:00-08:02:12Z >4-CPU burst.
  Per-task times stayed within ~10% of the clean runs.
- Mac deferred-grading windows ran the cohort with `controllers/docker-shim` (answers only the two pinned grader image IDs) so the
  grading VM stayed off during inference; grading ran afterwards on the real VM.
- Paiton guard wrapper and W3A8 weights (above); Mistral revision 8b1fcd46 -> 001e8a39.

## Comparison and recommended layouts

| Config | Decode code/prose tok/s | 8K prefill tok/s | Agents (BYOK) | Memory used | Leaves free |
|---|---|---|---|---|---|
| Glimmer, R9700 Paiton 240 W | 264 / 118 (prose at 300 W) | 3,270 | 23/26 full; 8/8 tune, 24 s median | R9700 32 GB only (exact use not recorded) | all Strix memory |
| Nano, iGPU Crucible | 85-95 | ~2,840 | 8/8, 165 s | ~57 GiB GTT (4x262K) | R9700 + ~60 GB |
| Flash-Next, iGPU Halogen (standing) | — | — | 24/26 full; 8/8, 189 s | standing 4x256K | R9700 |
| Flash-Next, iGPU Crucible | 105 / 61 | ~2,000 | 4/8 | ~60 GiB | R9700 |
| Flash-Next hybrid (llama.cpp) | ~25 | — | not run | — | — |
| Glimmer, Mac Splash | 175 / 66 | 1,265 | 8/8 medium, 49 s | Mac unified memory | — |

Concurrency (Glimmer R9700): short N=1/2/4/8 300/370/615/969 tok/s aggregate; N=4 x 192K 374 tok/s, 3.9 s follow-up; N=8 x 128K 461
tok/s, 5 s follow-up. 210 W at N=4 costs ~20% aggregate, so 240 W is the cap.

1. **ai-02 = Glimmer on the R9700 (Paiton, 240 W) + Flash-Next on the iGPU (Halogen, standing).** Fast agent tier plus the strongest
   local generalist; interference is negligible.
2. **ai-02 = Glimmer on the R9700 alone carrying ~4 agents**, freeing the Strix memory for Nano (Crucible, 4x262K) or other work.
3. **Mac = Glimmer on Splash at medium effort** as the portable/offline agent tier (8/8 at 49 s) when the boxes are busy.
