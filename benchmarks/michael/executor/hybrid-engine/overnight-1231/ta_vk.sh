#!/bin/bash
# Track A on Vulkan: llama.cpp server-vulkan b13741 (sha256:980b9747...), RADV; Nano MXFP4, 4 slots x 32K, conc_bench N=1/N=4.
cd ~/nc/hybrid; out=ta-vk.jsonl; IMG=ghcr.io/ggml-org/llama.cpp@sha256:980b9747963bf9cfbd58845e547f09974cd201a19369505d880b33144d2877be
L15="3|4|5|7|8|9|10|12|13|14|15|17|18|19|20"
srv(){ label=$1; shift; sync; echo 3 | sudo -n tee /proc/sys/vm/drop_caches >/dev/null; ~/nc/ttm_drain.sh >/dev/null; podman rm -f ta-vk >/dev/null 2>&1
  podman run -d --name ta-vk --network host --device /dev/dri --group-add keep-groups -v $HOME/models/nano-gguf:/m:ro,Z $IMG \
    -m /m/NemoChonk-Nano-95B-A7B-Preview-MXFP4.gguf --alias nano -ngl 999 -fa on -c 131072 -np 4 --jinja --host 127.0.0.1 --port 8757 "$@" >/dev/null
  for i in $(seq 300); do curl -s -m3 127.0.0.1:8757/health | grep -q ok && break; [ "$(podman inspect -f {{.State.Running}} ta-vk 2>/dev/null)" = true ] || break; sleep 3; done
  if curl -s -m3 127.0.0.1:8757/health | grep -q ok; then
    for n in 1 4; do r=$(timeout 1800 python3 conc_bench.py http://127.0.0.1:8757/v1 nano $n none 512 1500); echo "{\"label\":\"$label\",\"result\":$r}" >> $out; done
  else echo "{\"label\":\"$label\",\"error\":\"$(podman logs ta-vk 2>&1 | grep -i -E "error|fail|memory|unknown" | tail -3 | tr -d "\"" | tr "\n" " " | cut -c1-400)\"}" >> $out; fi
  podman logs ta-vk > ta-vk-$label.log 2>&1; podman stop -t 20 ta-vk >/dev/null 2>&1; podman rm -f ta-vk >/dev/null 2>&1; }
srv A0v-igpu-only --device Vulkan1
srv A3v-trunk+15L-r9700 --device Vulkan0,Vulkan1 -ts 1,0 -ot "blk\.($L15)\.ffn_(up|down)_exps=Vulkan0,ffn_(up|down)_exps=Vulkan1"
echo '{"label":"DONE"}' >> $out
