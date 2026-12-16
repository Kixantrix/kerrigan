#!/bin/bash
F=/Users/mvh/.copilot/session-state/aedc6f27-7928-4104-92d4-6bd71919d020/files; C=$F/controllers; L=$F/strixfold/window.log
S=/Users/mvh/.copilot/session-state/a45ee9a4-394e-4af7-afba-d8f78ae19672/files/local-mxc; P=$S/validation-venv/bin/python
SSH="ssh -i $HOME/.ssh/homelab_ed25519 -o BatchMode=yes"
log(){ echo "$(date -u +%FT%TZ) $*" >> $L; }
until grep -q "Config 1 full 26 done" $L; do sleep 60; done
export MB_CLIENT_DIR=$F/native-conc-v26 MB_PORT=18080 MB_SERVER_CONTEXT=262144 MB_REQUEST_SECONDS=2400 MB_OUTPUT_CAP=32768 MB_SAMPLING_PROFILE=deepseek-recommended MB_THINKING_HONORED=unverified MB_DEFER_FINALIZE=1
export MB_LEVELS="1 2 4" MB_LEVEL_HOURS=2
export MB_PROBE_DISCLOSURE="StrixFold TP2 DeepSeek-V4.1-Flash-1214 (nixlab @31507125, local lock, not StrixFold-verified), 1 USB4 cable, CONTEXT 262,144 shared by STREAMS=4, DRAFTS=1, ROCm 10.1 Podman; sampling T1/top_p1/top_k56; frozen 8-task subset; client v27."
log "Config 1 sweep start"
$C/home_sweep.sh mbr5-sweep-sf1214-256k 100.102.141.104 dsv41 none mbr5-v27-local-safety "StrixFold TP2 12e6aaa+976e601, DeepSeek-V4.1-Flash-1214, 1 USB4 cable, CONTEXT 262144, 4 streams" "nixlab 1214 EXL3 2.91bpw @31507125 (local lock)" > $F/mbr5-sweep-sf1214-256k.log 2>&1
log "Config 1 sweep done"
timeout 7200 $P $C/context_depth_probe.py $S/mbr5-ctxdepth-sf1214-256k http://100.102.141.104:18080/v1 dsv41 --depths 32768,131072,240000 --kinds retrieval,code-edit --timeout 3000 --seed mb-sf1214-depth --code-chars-per-token 2.73 >> $L 2>&1
log "Config 1 depth done"
# Config 2: 1M context, same bundle (R=1048576), restart the pair
$SSH ops@100.78.2.50 'cd ~/tfp/deploy/current/tools/dsv41-hip && C=/home/ops/tfp/run/conf/mb-1214-256k.conf && podman exec -w $PWD -e TF_SERVE_CONF=$C strixfold ./first_light.sh down; C2=/home/ops/tfp/run/conf/mb-1214-1m.conf; sed "s|^CONTEXT=[^ ]*|CONTEXT=1048527|" $C > $C2; scp -q $C2 node0:tfp/run/conf/; timeout 2400 podman exec -w $PWD -e TF_SERVE_CONF=$C2 strixfold ./first_light.sh up > ~/tfp/first-light-1214-1m.log 2>&1; tail -3 ~/tfp/first-light-1214-1m.log' >> $L 2>&1
log "Config 2 up: $(curl -s -m5 http://100.102.141.104:18080/health | head -c 200)"
timeout 14400 $P $C/context_depth_probe.py $S/mbr5-ctxdepth-sf1214-1m http://100.102.141.104:18080/v1 dsv41 --depths 32768,131072,262144,524288,950000 --kinds retrieval,code-edit --timeout 3600 --seed mb-sf1214-depth1m --code-chars-per-token 2.73 >> $L 2>&1
log "Config 2 depth done"
$SSH ops@100.78.2.50 'cd ~/tfp/deploy/current/tools/dsv41-hip && podman exec -w $PWD -e TF_SERVE_CONF=/home/ops/tfp/run/conf/mb-1214-1m.conf strixfold ./first_light.sh down' >> $L 2>&1
for h in 100.78.2.50 100.102.141.104; do $SSH ops@$h 'systemctl --user start halogen' ; done
sleep 120
for h in 100.78.2.50 100.102.141.104; do log "restore $h: $(curl -s -m5 http://$h:8731/health | python3 -c 'import json,sys;d=json.load(sys.stdin);print(d.get("version"),d.get("slots"),d.get("context"),d.get("kv_pool_positions"))' 2>&1)"; done
log "WINDOW END: Halogen restored"
