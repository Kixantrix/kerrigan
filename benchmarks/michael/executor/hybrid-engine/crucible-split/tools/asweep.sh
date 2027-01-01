#!/bin/bash
cd ~/nc; export XDG_RUNTIME_DIR=/run/user/1000; U=http://localhost:8790/v1; M=nemochonk-nano-95b-a7b-preview
for T in 0 1024 2048 4096; do
  MB_FRACSPLIT=148 PLUGIN=$HOME/nc/hybrid/plugins/inv-frac3.so CR_EXTRA_ENV="-e MB_DRAFT_DEPTHS=3,3,3,1,0,0,0,0 -e MB_PREFILL_WEIGHTS_DEVICE=1 -e MB_NATIVE_MIN_ROWS=$T" MB_KV_HYBRID=1 MB_KV_DEVICE=1 MB_KV_EXTRA_GIB=24 MB_IGPU_GIB=84 MB_SPLIT_LAYERS=2-27 timeout 900 ./cr_inv.sh --ctx 262144 --streams 8 --no-vision --conversation-cache-mib 4096 --memory-reserve-gib 1 > hybrid/inv-adapt$T.log 2>&1
  curl -s -m3 $U/models >/dev/null || { echo "T=$T START FAILED"; continue; }
  echo "== MB_NATIVE_MIN_ROWS=$T"
  for w in 300 300 800 6000; do python3 prefill_probe.py $U $w 2>&1 | tail -1; done
  timeout 900 python3 ttft_load.py $U $M 0 6000 2>&1 | tail -2 | cut -c1-110
  timeout 900 python3 lplong.py $U hybrid/lplong600-adapt$T.json 600 3 >/dev/null 2>&1 && echo lplong-ok
done
python3 lplong.py --cmp hybrid/lplong600-adapt0.json hybrid/lplong600-adapt2048.json
python3 lplong.py --cmp hybrid/lplong600-adapt0.json hybrid/lplong600-adapt4096.json
