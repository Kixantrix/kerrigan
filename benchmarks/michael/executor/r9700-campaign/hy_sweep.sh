#!/bin/bash
# Flash-Next hybrid (lane B) microbench: llama.cpp 2bbde6cd1 HIP (gfx1151+gfx1201), UD-Q4_K_XL + shared Q8_0 MTP draft, ctx 65536, 1 slot.
cd ~/nc; M=/m/UD-Q4_K_XL/Qwen3.8-Flash-Next-UD-Q4_K_XL-00001-of-00004.gguf; DR=/m/MTP/mtp-Qwen3.8-Flash-Next-shared-Q8_0.gguf
run(){ label=$1; shift
  systemctl --user stop hy-llama 2>/dev/null; for i in $(seq 60); do podman container exists hy-llama || break; sleep 2; done; systemctl --user reset-failed hy-llama 2>/dev/null
  sync; echo 3 | sudo -n tee /proc/sys/vm/drop_caches >/dev/null
  systemd-run --user --unit hy-llama -p KillSignal=SIGINT podman run --rm --name hy-llama --network host --device /dev/kfd --device /dev/dri --group-add keep-groups --security-opt seccomp=unconfined \
    -v $HOME/nc:/w:Z -v /srv/models/lucebox-flashnext:/m:ro,Z -e LD_LIBRARY_PATH=/w/llama.cpp/build-hip2/bin localhost/strixfold-rocm:latest \
    /w/llama.cpp/build-hip2/bin/llama-server -m $M --alias flashnext -ngl 999 -fa on -c 65536 -np 1 --jinja --metrics --host 127.0.0.1 --port 8755 "$@" >/dev/null
  for i in $(seq 200); do curl -s -m3 127.0.0.1:8755/health | grep -q ok && break; systemctl --user is-active -q hy-llama || break; sleep 3; done
  vr=$(( $(cat /sys/class/drm/card1/device/mem_info_vram_used)/1048576 )); gt=$(( $(cat /sys/class/drm/card2/device/mem_info_gtt_used)/1048576 ))
  r=$(timeout 900 python3 gen_bench.py http://127.0.0.1:8755/v1 flashnext none 0.0 1 2>&1 | tail -1); case "$r" in "{"*) ;; *) r="\"$(echo "$r" | tr -d '"' | cut -c1-200)\"";; esac
  echo "{\"label\":\"$label\",\"args\":\"$*\",\"r9700_vram_mib\":$vr,\"igpu_gtt_mib\":$gt,\"result\":$r}" >> hy-sweep.jsonl; }
run igpu-mtp --device ROCm1 -md $DR --spec-type draft-mtp -ngld 999 -devd ROCm1
run igpu-nomtp --device ROCm1
run layers-1to3-mtp --device ROCm0,ROCm1 -ts 1,3 -md $DR --spec-type draft-mtp -ngld 999 -devd ROCm0
run dense-r9700-exps-igpu-mtp --device ROCm0,ROCm1 -ot "ffn_(up|down|gate)_exps=ROCm1" -md $DR --spec-type draft-mtp -ngld 999 -devd ROCm0
run dense-r9700-exps-igpu-nomtp --device ROCm0,ROCm1 -ot "ffn_(up|down|gate)_exps=ROCm1"
systemctl --user stop hy-llama; echo '{"label":"HY SWEEP DONE"}' >> hy-sweep.jsonl
