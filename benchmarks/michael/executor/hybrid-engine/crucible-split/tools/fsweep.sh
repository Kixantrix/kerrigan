#!/bin/bash
# usage: fsweep.sh LABEL FRAC LAYERS  -> N=1/4/8 + deep 4x188K on the fractional split (pfw, hybrid KV 24 GiB, depth policy)
cd ~/nc; export XDG_RUNTIME_DIR=/run/user/1000; U=http://localhost:8790/v1; M=nemochonk-nano-95b-a7b-preview
lab=$1; frac=$2; layers=$3
MB_FRACSPLIT=$frac PLUGIN=$HOME/nc/hybrid/plugins/inv-frac2.so CR_EXTRA_ENV="-e MB_DRAFT_DEPTHS=3,3,3,1,0,0,0,0 -e MB_PREFILL_WEIGHTS_DEVICE=1" MB_KV_HYBRID=1 MB_KV_DEVICE=1 MB_KV_EXTRA_GIB=24 MB_IGPU_GIB=84 MB_SPLIT_LAYERS=$layers timeout 900 ./cr_inv.sh --ctx 262144 --streams 8 --no-vision --conversation-cache-mib 4096 --memory-reserve-gib 1 > hybrid/inv-$lab.log 2>&1
curl -s -m3 $U/models >/dev/null || { echo "$lab START FAILED: $(journalctl --user -u cr-split -n 50 --no-pager | grep crucible-split | grep -i "error\|abort\|refus" | tail -1 | cut -c1-160)"; exit 1; }
echo "== $lab frac=$frac layers=$layers $(journalctl --user -u cr-split -n 900 --no-pager | grep crucible-split | grep -o "hybrid KV pool: [0-9]* segments" | tail -1)"
timeout 2400 python3 nsweep.py $U inverted-$lab 1:- 4:- 8:- 2>&1 | python3 -c "
import sys,json
for l in sys.stdin:
  d=json.loads(l); p=d['per'] or []; print('  N',d['n'],'agg',d['agg'],'per-min',min(p) if p else None)"
timeout 2400 python3 conc_bench.py $U $M 4 none 64 188000 > /dev/null
r=$(timeout 1200 python3 conc_bench.py $U $M 4 none 512 188000)
echo "  deep4x188K $(echo $r | python3 -c "import sys,json; d=json.loads(sys.stdin.read()); print(d['aggregate_decode_tps'], min(d['per_stream_decode_tps']))")"
echo "$r" | python3 -c "import sys,json,time; d=json.loads(sys.stdin.read()); open('hybrid/split-sweep.jsonl','a').write(json.dumps({'label':'inverted-$lab','t':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'test':'deep4x188K','result':d})+'\n')"
