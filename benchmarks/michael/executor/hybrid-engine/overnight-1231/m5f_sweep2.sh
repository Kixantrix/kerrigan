#!/bin/bash
# Mistral 5 Flash resident across iGPU + R9700: llama.cpp 2bbde6cd1 HIP (gfx1151+gfx1201; NemoChonk #35028 + built-in MTP #35052),
# Xylolabs IQ2_XS @4ff9d767 (sha256-verified), ctx 131072, 1 slot, greedy microbench (gen_bench.py). ROCm0 = R9700, ROCm1 = iGPU.
cd ~/nc; M=/m/IQ2_XS/NemoChonk-Flash-422B-A24B-Preview-IQ2_XS-00001-of-00004.gguf
run(){ label=$1; shift
  systemctl --user stop m5l 2>/dev/null; for i in $(seq 60); do podman container exists m5l || break; sleep 2; done; systemctl --user reset-failed m5l 2>/dev/null
  sync; echo 3 | sudo -n tee /proc/sys/vm/drop_caches >/dev/null
  systemd-run --user --unit m5l -p KillSignal=SIGINT podman run --rm --name m5l --network host --device /dev/kfd --device /dev/dri --group-add keep-groups --security-opt seccomp=unconfined \
    -v $HOME/nc:/w:Z -v /srv/models/m5flash-iq2xs:/m:ro,Z -e LD_LIBRARY_PATH=/w/llama.cpp/build-hip2/bin localhost/strixfold-rocm:latest \
    /w/llama.cpp/build-hip2/bin/llama-server -m $M --alias mistral-5-flash -ngl 999 -fa on -c 131072 -np 1 --jinja --metrics --host 127.0.0.1 --port 8756 \
    --temp 1.0 --top-p 1.0 --min-p 0.005 "$@" >/dev/null
  for i in $(seq 400); do curl -s -m3 127.0.0.1:8756/health | grep -q ok && break; systemctl --user is-active -q m5l || break; sleep 3; done
  vr=$(( $(cat /sys/class/drm/card1/device/mem_info_vram_used)/1048576 )); gt=$(( $(cat /sys/class/drm/card2/device/mem_info_gtt_used)/1048576 ))
  r=$(timeout 1800 python3 gen_bench.py http://127.0.0.1:8756/v1 mistral-5-flash none 0.0 1 2>&1 | tail -1); case "$r" in "{"*) ;; *) r="\"$(journalctl --user -u m5l --no-pager -o cat | grep -i -E "error|fail|out of memory" | tail -2 | tr -d "\"" | tr "\n" " " | cut -c1-300) $(echo "$r" | tr -d "\"" | cut -c1-150)\"";; esac
  echo "{\"label\":\"$label\",\"args\":\"$*\",\"r9700_vram_mib\":$vr,\"igpu_gtt_mib\":$gt,\"result\":$r}" >> m5f-sweep2.jsonl; }

# sweep2 (overnight 2026-12-31): the IQ2_XS GGUF has no MTP tensors (draft-mtp unavailable). Dense (16.5 GiB) on the R9700 via -ts 1,0;
# experts (112.2 GiB, 36 MoE layers x ~3.1 GiB) on the iGPU except the listed layers. 1 slot, ctx 131072.
E="ffn_(up|down)_exps"
run D0-dense-r9700-all-exps-igpu --device ROCm0,ROCm1 -ts 1,0 -ot "$E=ROCm1"
run D2-dense+2L-r9700 --device ROCm0,ROCm1 -ts 1,0 -ot "blk\.(3|4)\.$E=ROCm0,$E=ROCm1"
run D3-dense+3L-r9700 --device ROCm0,ROCm1 -ts 1,0 -ot "blk\.(3|4|5)\.$E=ROCm0,$E=ROCm1"
systemctl --user stop m5l; echo "{\"label\":\"SWEEP2 DONE\"}" >> m5f-sweep2.jsonl
