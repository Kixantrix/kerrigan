#!/bin/bash
# Track A at depth: llama-server (2bbde6cd1 HIP) Nano MXFP4 on ai-01, 4 slots x 128K, fa on; conc_bench N=1 and N=4 with ~64K-token
# prompts (64,000 filler words); launched through mb_guard (check + memory cap + watchdog).
cd ~/nc/hybrid; out=ta-depth.jsonl; L15="3|4|5|7|8|9|10|12|13|14|15|17|18|19|20"
srv(){ label=$1; igpu=$2; dgpu=$3; shift 3; sync; echo 3 | sudo -n tee /proc/sys/vm/drop_caches >/dev/null; ~/nc/ttm_drain.sh >/dev/null; podman rm -f ta-srv >/dev/null 2>&1
  python3 ~/nc/mb_guard.py run --backend hip --igpu-gib $igpu --dgpu-gib $dgpu --mem-cap-gib 24 -- -d --name ta-srv --network host --device /dev/kfd --device /dev/dri \
    --group-add keep-groups --security-opt seccomp=unconfined -v $PWD/w:/w:Z -v $HOME/models/nano-gguf:/m:ro,Z --entrypoint /w/llama.cpp/build-hip2/bin/llama-server \
    localhost/strixfold-rocm:latest -m /m/NemoChonk-Nano-95B-A7B-Preview-MXFP4.gguf --alias nano -ngl 999 -fa on -c ${CTX:-524288} -np 4 --jinja --host 127.0.0.1 --port 8757 "$@" >/dev/null || { echo "{\"label\":\"$label\",\"error\":\"guard refused or podman failed\"}" >> $out; return; }
  python3 ~/nc/mb_guard.py watch ta-srv --floor-gib 6 & W=$!
  for i in $(seq 300); do curl -s -m3 127.0.0.1:8757/health | grep -q ok && break; [ "$(podman inspect -f {{.State.Running}} ta-srv 2>/dev/null)" = true ] || break; sleep 3; done
  if curl -s -m3 127.0.0.1:8757/health | grep -q ok; then
    for n in 1 4; do r=$(timeout 3000 python3 conc_bench.py http://127.0.0.1:8757/v1 nano $n none 256 64000); echo "{\"label\":\"$label\",\"result\":$r}" >> $out; done
  else echo "{\"label\":\"$label\",\"error\":\"$(podman logs ta-srv 2>&1 | grep -i -E "error|fail|memory" | tail -3 | tr -d "\"" | tr "\n" " " | cut -c1-300)\"}" >> $out; fi
  podman stop -t 20 ta-srv >/dev/null 2>&1; podman rm -f ta-srv >/dev/null 2>&1; kill $W 2>/dev/null; }
#srv A0-igpu-only 58 0 --device ROCm1
CTX=266240 srv A3-trunk+15L-r9700-ctx4x65K 32 29 --device ROCm0,ROCm1 -ts 1,0 -ot "blk\.($L15)\.ffn_(up|down)_exps=ROCm0,ffn_(up|down)_exps=ROCm1"
echo '{"label":"DONE"}' >> $out
