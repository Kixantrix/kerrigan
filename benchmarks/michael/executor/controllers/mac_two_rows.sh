#!/bin/bash
# User scope (2026-12-07): two full-26 Mac rows, Q4_K_XL @131K then Q3_K_XL @262K; grading batched afterwards.
F=/Users/mvh/.copilot/session-state/aedc6f27-7928-4104-92d4-6bd71919d020/files; C=$F/controllers; M=$HOME/models/q4small
L=$F/chain.log; log(){ echo "$(date -u +%FT%TZ) $*" >> $L; }
for i in $(seq 1 240); do pgrep -f "mac_fit2.sh" >/dev/null || break; sleep 15; done
log "two-row run start (iq4xs partial window exited)"
run_row() { # KEY CTX ALIAS LABEL
  out=$($M/serve.sh start $1 $2 2>&1 | tail -1); log "serve $1 $2: $out"
  python3 $C/mac_preflight.py 8090 > $F/$3.preflight.json || { log "preflight refused for $3"; return; }
  $F/mac_fit2.sh $3 $C/local_tasks_current26_r5.json $2 "Qwen4-35B-A3B $4 GGUF" "Qwen4-35B-A3B $4, full 26 (user scope: relaxed ~34 GB limit); synthetic gate footprint in mbr5-macfit-*" 6 > $F/$3.log 2>&1
  log "window $3 done"
}
run_row q4kxl 131072 mbr3-home-mac-q4kxl-128k-full "unsloth UD-Q4_K_XL (core 24.7 GB + 11.5 GB engram shard on CPU/mmap; gate 33.8 GB at 131K)"
run_row q3kxl 262144 mbr3-home-mac-q3kxl-256k-full "unsloth UD-Q3_K_XL (core 19.4 GB + engram shard on CPU/mmap; gate 33.9 GB at 262K)"
$M/serve.sh stop >/dev/null 2>&1; log "server stopped"
/opt/homebrew/bin/colima start -p mbench >/dev/null 2>&1; /opt/homebrew/bin/docker context use colima >/dev/null 2>&1; log "bench VM restarted; grading batch pending"
