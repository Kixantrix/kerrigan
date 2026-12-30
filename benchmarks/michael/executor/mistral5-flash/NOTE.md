# Mistral 5 Flash (NemoChonk-Flash-422B-A24B-Preview) on ai-02 — exploratory note (2026-12-30), PAUSED

Paused by the user until the hybrid-engine project builds a custom inference setup (phase 2). Exploratory, never pooled.

## ds4 / DwarfStar (antirez), ai-02 iGPU (Radeon 8060S), ROCm

- Engine: `docker.io/kyuz0/strix-halo-ds4-toolbox@sha256:915067140c10fd0ef81ff9ca163633995067544c6bb2d10a7861708edfd91727`
  (rocm-10.0, built 2026-12-27; its ds4 includes Mistral 5 Flash support). Our own source build of ds4 @18495dcc was not
  needed (the toolbox ships no HIP headers).
- Weights: `antirez/mistral-5-flash-gguf@f3639b3daa3608f55d69946f167ae776253a96f5`, sha256-verified:
  `...-Q8_0-Q2_K.gguf` ("balanced", 147.41 GiB, `83381daf...`) and `...-Q8_0-TQ2-TQ2_5-layer.gguf` (133.75 GiB, `95aef41a...`).
- **No iGPU + R9700 placement:** ds4's ROCm backend is single-GPU (`ds4_rocm_compat.cu`: `ds4_gpu_init_multi` refuses
  `n_gpus != 1`; Mistral 5 rejects multi-GPU outside CUDA). So the weights (> 124 GiB GTT) run with SSD expert streaming.
- **Allocation limit:** with the default 82.44 GiB expert cache, both 262K and 131K contexts fail a fixed 38,680 MiB ROCm
  allocation ("29–33 GiB usable after excluding CMA, 2 GiB OS reserve"); with `--ssd-streaming-cache-experts 60GB` at
  131,072 context it serves (plan: KV 4.12 + buffers 2.65 + resident 16.76 + expert cache ~53.5 + prefill reserve ~6.5 =
  83.5 GiB). The server is single-sequence (1 slot) and reports `input_modalities: ["text","image"]`.
- Microbench (`gen_bench.py`, greedy — ds4 allows `ignore_eos` only at temperature 0; embedded MTP on):

| Weights | Expert slots | Code decode | Prose decode | 8K prefill | 8K first token | 32K prefill |
|---|---|---|---|---|---|---|
| Q2_K balanced | 7,892 | 10.6 tok/s | 11.0 tok/s | 101.7 tok/s | 79.0 s | 104.7 tok/s (306 s) |
| TQ2 | 8,962 | 11.2 tok/s | 11.5 tok/s | 144.2 tok/s | 55.7 s | 147.1 tok/s (218 s) |

- Smoke (Q2_K, high effort, ds4 default Mistral sampling T1.0/top_p 1.0/min_p 0.005): correct `is_leap` and both answers
  (`m5f-smoke.txt`).
- Both GGUFs were deleted after benchmarking for disk (one ~150 GB file fits at a time); re-downloadable at the pinned
  revision. The llama.cpp resident iGPU+R9700 split (Xylolabs IQ2_XS @4ff9d767, `m5f_llama_sweep.sh`) was not measured:
  paused before the download completed (partial deleted).
- Against the tune rule (~20 tok/s decode), ds4 SSD streaming is well below it.
