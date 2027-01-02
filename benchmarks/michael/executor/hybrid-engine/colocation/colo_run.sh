#!/bin/bash
# Co-residence measurement on ai-02 (E+vision Nano split + decider on the iGPU + R2T2 STT on the NPU + voice/TTS on CPU).
cd ~/nc; U=http://localhost:8790/v1; M=nemochonk-nano-95b-a7b-preview; PY=/srv/voice/home/light-venv/bin/python
nano() {  # label
  for n in 1 4 8; do python3 nsweep.py $U colo-$1 $n:- 2>/dev/null | python3 -c "
import sys,json
for l in sys.stdin:
  d=json.loads(l); p=d['per'] or []; print('  $1 N',d['n'],'agg',d['agg'],'per-min',min(p) if p else None)"; done
  for w in 300 300; do python3 prefill_probe.py $U $w 2>&1 | tail -1 | sed "s/^/  $1 p640 /"; done
  timeout 600 python3 ttft_load.py $U $M 0 6000 2>&1 | tail -1 | cut -c1-140 | sed "s/^/  $1 warm12k /"
}
echo "== stack loaded, idle  $(free -g | awk '/Mem/{print "MemAvailable",$7"G"}')  GTT $(($(cat /sys/class/drm/card2/device/mem_info_gtt_used)/1073741824))G"
nano idle
echo "== stack active (simulated call load: TTS + STT + decider loop)"
$PY colo_probe.py load 900 > hybrid/colo-load.out 2>/dev/null &
LP=$!; sleep 20
nano active
kill $LP 2>/dev/null; wait $LP 2>/dev/null
echo "== components under Nano N=8 load"
(timeout 900 python3 conc_bench.py $U $M 8 none 4096 > /dev/null 2>&1) &
NP=$!; sleep 15
$PY colo_probe.py measure hybrid/colo-under-nano.json 2>/dev/null | python3 -c "
import sys,json
d=json.loads(sys.stdin.read().strip().splitlines()[-1])
print('  tts rtf', [r['rtf'] for r in d['tts']]); print('  stt s', [r['latency_s'] for r in d['stt']], [r['heard'] for r in d['stt']]); print('  decider ms', [r['latency_ms'] for r in d['decider']])"
(cd /srv/decider && DECIDER_URL=http://127.0.0.1:8792/v1/systemone timeout 600 python3 decider_http.py 2>&1 | tail -1 | sed 's/^/  decider eval under Nano: /')
kill $NP 2>/dev/null; wait $NP 2>/dev/null
echo "== end  $(free -g | awk '/Mem/{print "MemAvailable",$7"G"}')  swap $(free -g | awk '/Swap/{print $3}')G"
