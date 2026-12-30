#!/bin/bash
# Mistral 5 Flash resident across iGPU + R9700: llama.cpp 2bbde6cd1 HIP (gfx1151+gfx1201; NemoChonk #35028 + built-in MTP #35052),
# Xylolabs IQ2_XS @4ff9d767 (sha256-verified), ctx 131072, 1 slot, greedy microbench (gen_bench.py). ROCm0 = R9700, ROCm1 = iGPU.
cd ~/nc; M=/m/IQ2_XS/NemoChonk-Flash-422B-A24B-Preview-IQ2_XS-00001-of-00004.gguf
run(){ label=$1; shift
  systemctl --user stop m5l 2>/dev/null; for i in $(seq 60); do podman container exists m5l || break; sleep 2; done; systemctl --user reset-failed m5l 2>/dev/null
  sync; echo 3 | sudo -n tee /proc/sys/vm/drop_caches >/dev/null
  systemd-run --user --unit m5l -p KillSignal=SIGINT podman run --rm --name m5l --network host --device /dev/kfd --device /dev/dri --group-add keep-groups --security-opt seccomp=unconfined \
    -v $HOME/nc:/w:Z -v /srv/models/m5flash-iq2xs:/m:ro,Z -e LD_LIBRARY_PATH=/w/llama.cpp/build-hip2/bin localhost/strixfold-rocm:latest \
    /w/llama.cpp/build-hip2/bin/llama-server -m $M --alias mistral-5-flash -ngl 999 -fa on -c 131072 -np 1 --jinja --metrics --host 0.0.0.0 --port 8756 \
    --temp 1.0 --top-p 1.0 --min-p 0.005 "$@" >/dev/null
  for i in $(seq 400); do curl -s -m3 127.0.0.1:8756/health | grep -q ok && break; systemctl --user is-active -q m5l || break; sleep 3; done
  vr=$(( $(cat /sys/class/drm/card1/device/mem_info_vram_used)/1048576 )); gt=$(( $(cat /sys/class/drm/card2/device/mem_info_gtt_used)/1048576 ))
  r=$(timeout 1800 python3 gen_bench.py http://127.0.0.1:8756/v1 mistral-5-flash none 0.0 1 2>&1 | tail -1); case "$r" in "{"*) ;; *) r="\"$(journalctl --user -u m5l --no-pager -o cat | grep -i -E "error|fail|out of memory" | tail -2 | tr -d "\"" | tr "\n" " " | cut -c1-300) $(echo "$r" | tr -d "\"" | cut -c1-150)\"";; esac
  echo "{\"label\":\"$label\",\"args\":\"$*\",\"r9700_vram_mib\":$vr,\"igpu_gtt_mib\":$gt,\"result\":$r}" >> m5f-llama-sweep.jsonl; }
X="ffn_(up|down|gate)_exps"
run A-dense-r9700-exps-igpu-mtp --device ROCm0,ROCm1 -ot "$X=ROCm1" --spec-type draft-mtp
run A-dense-r9700-exps-igpu-nomtp --device ROCm0,ROCm1 -ot "$X=ROCm1"
run C-A+10-expert-layers-r9700-mtp --device ROCm0,ROCm1 -ot "blk\.[0-9]\.$X=ROCm0,$X=ROCm1" --spec-type draft-mtp
run B-layers-1to3-mtp --device ROCm0,ROCm1 -ts 1,3 --spec-type draft-mtp
systemctl --user stop m5l; echo "{\"label\":\"SWEEP DONE\"}" >> m5f-llama-sweep.jsonl
