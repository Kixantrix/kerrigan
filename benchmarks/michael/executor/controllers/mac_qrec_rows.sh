#!/bin/bash
# User (AFK, 2026-12-08): rerun with Qwen model-card sampling + --cache-ram 2048; Q4_K_XL @131K then Q3_K_XL @262K, then
# optionally Q4_K_M @131K (executor's judgment, flag file). Grading batched afterwards.
F=/Users/mvh/.copilot/session-state/aedc6f27-7928-4104-92d4-6bd71919d020/files; C=$F/controllers; M=$HOME/models/q4small
L=$F/chain.log; log(){ echo "$(date -u +%FT%TZ) $*" >> $L; }
export MB_SAMPLING_PROFILE=qwen-recommended SERVE_EXTRA_ARGS="--cache-ram 2048"
row() { # KEY CTX ALIAS LABEL
  [ "$5" = skip-serve ] || { out=$($M/serve.sh start $1 $2 2>&1 | tail -1); log "serve $1 $2 (cache-ram 2048): $out"; }
  python3 $C/mac_preflight.py 8090 > $F/$3.preflight.json || { log "preflight refused for $3"; return; }
  $F/mac_fit2.sh $3 $C/local_tasks_current26_r5.json $2 "Qwen4-35B-A3B $4 GGUF" "Qwen4-35B-A3B $4, full 26 RERUN under Qwen model-card sampling (temperature 0.6, top_p 0.95, top_k 20, min_p 0, presence_penalty 1.5) with llama-server --cache-ram 2048 (host prompt-cache cap); user-approved rerun of the greedy T=0 row whose losses were 32K reasoning-only runaways" 6 > $F/$3.log 2>&1
  log "window $3 done"
}
/opt/homebrew/bin/colima stop -p mbench >/dev/null 2>&1; log "qrec rows start (bench VM stopped); first attempt 17:29:54Z refused by a preflight false positive (wrapper args mentioned llama-server), fixed"
row q4kxl 131072 mbr3-home-mac-q4kxl-128k-qrec "unsloth UD-Q4_K_XL (core 24.7 GB + engram shard on CPU/mmap)" skip-serve
row q3kxl 262144 mbr3-home-mac-q3kxl-256k-qrec "unsloth UD-Q3_K_XL (core 19.4 GB + engram shard on CPU/mmap)"
if [ -e $F/qrec-run-q4km ]; then row q4km 131072 mbr3-home-mac-q4km-128k-qrec "unsloth UD-Q4_K_M (core 23.7 GB + engram shard on CPU/mmap)"; fi
$M/serve.sh stop >/dev/null 2>&1; log "server stopped"
/opt/homebrew/bin/colima start -p mbench >/dev/null 2>&1; /opt/homebrew/bin/docker context use colima >/dev/null 2>&1; log "bench VM restarted; grading batch pending (qrec)"
