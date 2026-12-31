#!/bin/bash
# Track A at concurrency: llama-server (2bbde6cd1 HIP) Nano MXFP4 on ai-01, 4 slots x 32K, fa on; conc_bench N=1 and N=4.
cd ~/nc/hybrid; out=ta-server.jsonl
L15="3|4|5|7|8|9|10|12|13|14|15|17|18|19|20"
srv(){ label=$1; shift; sync; echo 3 | sudo -n tee /proc/sys/vm/drop_caches >/dev/null
  podman rm -f ta-srv >/dev/null 2>&1
  podman run -d --name ta-srv --network host --device /dev/kfd --device /dev/dri --group-add keep-groups --security-opt seccomp=unconfined \
    -v $PWD/w:/w:Z -v $HOME/models/nano-gguf:/m:ro,Z --entrypoint /w/llama.cpp/build-hip2/bin/llama-server localhost/strixfold-rocm:latest \
    -m /m/NemoChonk-Nano-95B-A7B-Preview-MXFP4.gguf --alias nano -ngl 999 -fa on -c 131072 -np 4 --jinja --host 127.0.0.1 --port 8757 "$@" >/dev/null
  for i in $(seq 200); do curl -s -m3 127.0.0.1:8757/health | grep -q ok && break; podman container exists ta-srv || break; sleep 3; done
  if curl -s -m3 127.0.0.1:8757/health | grep -q ok; then
    for n in 1 4; do r=$(timeout 1800 python3 conc_bench.py http://127.0.0.1:8757/v1 nano $n none 512 1500); echo "{\"label\":\"$label\",\"args\":\"$(echo "$*" | sed "s/\"/'/g")\",\"result\":$r}" >> $out; done
  else echo "{\"label\":\"$label\",\"args\":\"$(echo "$*" | sed "s/\"/'/g")\",\"error\":\"$(podman logs ta-srv 2>&1 | grep -i -E "error|fail|memory|unknown" | tail -3 | tr -d "\"" | tr "\n" " " | cut -c1-400)\"}" >> $out; fi
  podman logs ta-srv > ta-srv-$label.log 2>&1; podman rm -f ta-srv >/dev/null 2>&1; }
srv A0-igpu-only --device ROCm1
srv A3-trunk+15L-r9700 --device ROCm0,ROCm1 -ts 1,0 -ot "blk\.($L15)\.ffn_(up|down)_exps=ROCm0,ffn_(up|down)_exps=ROCm1"
srv A3-mtp --device ROCm0,ROCm1 -ts 1,0 -ot "blk\.($L15)\.ffn_(up|down)_exps=ROCm0,ffn_(up|down)_exps=ROCm1" -md /m/mtp-NemoChonk-Nano-95B-A7B-Preview-MXFP4.gguf --spec-type draft-mtp -ngld 999 -devd ROCm0
echo '{"label":"DONE"}' >> $out
