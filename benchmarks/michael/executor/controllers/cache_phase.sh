#!/bin/bash
# cache_phase.sh PHASE : run 32K/128K/~240K retrieval probes (seed mb-cache-1, same prompts every phase), /cache snapshots around each
S=/Users/mvh/.copilot/session-state/a45ee9a4-394e-4af7-afba-d8f78ae19672/files/local-mxc; C=$(dirname $0); P=$S/validation-venv/bin/python
PH=$1; E=http://100.78.2.50:8731; OUT=$S/mbr5-cache-ai01-halogen-fn-4x256k/$PH; mkdir -p $OUT || exit 1
snap() { curl -s -m 10 $E/cache > $OUT/cache-$1.json; curl -s -m 10 $E/health > $OUT/health-$1.json; }
for D in 32768 131072 262144; do
  snap before-$D
  timeout 1500 $P $C/context_depth_probe.py $OUT/d$D $E/v1 halogen-qwen3.8-flash-next --depths $D --kinds retrieval --timeout 1200 --seed mb-cache-1 2>&1 | tail -1
  snap after-$D
done
# writes are behind the request: wait (bounded) for disk.persisted to settle
prev=""; for i in $(seq 1 60); do cur=$(curl -s -m 10 $E/cache | python3 -c "import json,sys;d=json.load(sys.stdin)['disk'];print(d.get('persisted'),d.get('bytes'))"); [ "$cur" = "$prev" ] && break; prev=$cur; sleep 10; done
snap settled; echo "phase $PH done settled=$cur"
