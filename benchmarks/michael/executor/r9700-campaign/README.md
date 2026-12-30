# R9700 campaign (December 29-30, 2026): engines, weights and microbench evidence

Exploratory tune-mode evidence on ai-02 (Strix Halo iGPU gfx1151 + Radeon AI PRO R9700 gfx1201). Not scored, never pooled.
Reusable as the hybrid-engine baseline: every engine, commit, weight hash and prompt is pinned here.

## Engines and weights

| Lane | Engine | Pin | Weights (pinned) |
|---|---|---|---|
| Glimmer, R9700 | Paiton (vLLM 0.33 + paiton plugin, ROCm 10) | image `ghcr.io/eliovp/paiton-vllm-plugin@sha256:0957f6ed...6119` (release `muse-glimmer-1.5-30b-rocm10-vllm033-20261228-r2`, repo tag 3244a73) | `EliovpAI/Muse-Glimmer-1.5-30B-W3A8-Paiton-RDNA4` snapshot `ce433403` (r2), drafter `...-DFlash2-W4A8-Paiton-RDNA4` snapshot `2853afb8` (r1) |
| Glimmer, R9700 (reference) | llama.cpp master `2bbde6cd1` HIP, gfx1151+gfx1201 build in `localhost/strixfold-rocm` | `build_hip2.sh` | `meta-models/Muse-Glimmer-1.5-30B-GGUF@916bf4e6`: Q4_K `ded20b3b...` + DFlash-2 `f60ab6de...` |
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
