#!/bin/bash
# MTPLX 3.0.0 chain: gate d (attempt 2, server kept) -> full-26 window -> stop server -> restore standing llama.cpp.
F=/Users/mvh/.copilot/session-state/aedc6f27-7928-4104-92d4-6bd71919d020/files; C=$F/controllers; L=$F/mtplx300.log
G=$F/mtplx300/gates-r2; A=mbr3-home-mac-mtplx300-qwen4-full
log(){ echo "$(date -u +%FT%TZ) $*" >> $L; }
restore() {
  p=$(cat $G/serving.json 2>/dev/null | python3 -c "import json,sys;print(json.load(sys.stdin)['pid'])" 2>/dev/null)
  [ -n "$p" ] && kill -INT $p 2>/dev/null && for i in $(seq 90); do kill -0 $p 2>/dev/null || break; sleep 1; done
  [ -n "$p" ] && kill -0 $p 2>/dev/null && kill $p
  pgrep -f "mtplx.server.openai.*--port 8092" && log "WARN mtplx still alive"
  launchctl bootstrap gui/501 $HOME/Library/LaunchAgents/local.qwen4-llama.plist; log "standing bootstrap rc=$?"
  for i in $(seq 120); do curl -s -m2 -o /dev/null -w "%{http_code}" 127.0.0.1:8090/health | grep -q 200 && break; sleep 2; done
  log "standing health $(curl -s -m2 -o /dev/null -w '%{http_code}' 127.0.0.1:8090/health) pid $(pgrep -f 'llama-server.*--port 8090')"
}
/opt/homebrew/bin/colima stop -p mbench >/dev/null 2>&1; log "bench VM stopped rc=$?"
cd $C && python3 mtplx_gates.py $G --gates=d --keep-serving >> $L 2>&1
if [ -e $G/ALL-GATES-PASS.json ]; then
  log "gate d PASS (attempt 2); starting full-26 window $A"
  $F/mac_mtplx.sh $A $C/local_tasks_current26_r5.json 6 > $F/$A.log 2>&1
  log "window $A done: $(tail -2 $F/$A.log | tr '\n' ' ')"
else
  log "gate d attempt 2 did not pass; no window"
fi
restore
log "chain done"
