#!/bin/bash
F=/Users/mvh/.copilot/session-state/aedc6f27-7928-4104-92d4-6bd71919d020/files; C=$F/controllers; L=$F/strixfold/window.log
S=/Users/mvh/.copilot/session-state/a45ee9a4-394e-4af7-afba-d8f78ae19672/files/local-mxc; P=$S/validation-venv/bin/python
SSH="ssh -i $HOME/.ssh/homelab_ed25519 -o BatchMode=yes"; E=http://100.102.141.104:18080/v1
log(){ echo "$(date -u +%FT%TZ) $*" >> $L; }
H=$(curl -s -m5 http://100.102.141.104:18080/health | head -c 160); log "CONFIRM v30 server: $H"
case "$H" in *'"status": "ok"'*) ;; *) log "CONFIRM ABORT: server not healthy"; exit 3;; esac
for h in 100.78.2.50 100.102.141.104; do $SSH ops@$h 'rm -f /tmp/sfl.stop; systemd-run --user --unit sf-link-sampler bash -c "~/tfp/sf_link_sampler.sh ~/tfp/link-confirm-v30-$(hostname).tsv /tmp/sfl.stop"' >> $L 2>&1; done
log "link samplers started"
cd $F/native-v30
export DOCKER_HOST=unix://$HOME/.colima/mbench/docker.sock DOCKER_CONFIG=$S/docker-buildkit-v10 PYTHONPATH=. MB_BYOK_SAFETY=mbr5-v30-safety MB_BYOK_REPO=$F/native-v30
log "CONFIRM v30 BYOK full 26 start (parallel tools on, inline grading)"
caffeinate -i timeout 54000 $P $C/byok_cohort.py mbr3-byok-v30-sf1214-1m dsv41 $E '*:18080' $C/local_tasks_current26_r5.json >> $L 2>&1
log "BYOK full 26 done"
log "N=4 phase start"
caffeinate -i timeout 3600 $P $C/decode_microbench.py $S/mbr5-microbench-sf1214-1m-v30win $E dsv41 --levels 1,4 >> $L 2>&1
caffeinate -i timeout 3600 $P $C/concurrent_long.py $S/mbr5-conclong-sf1214-1m-v30 $E dsv41 4 65536 >> $L 2>&1
log "N=4 phase done"
for h in 100.78.2.50 100.102.141.104; do $SSH ops@$h 'touch /tmp/sfl.stop'; done
$SSH ops@100.78.2.50 'cd ~/tfp/deploy/current/tools/dsv41-hip && podman exec -w $PWD -e TF_SERVE_CONF=/home/ops/tfp/run/conf/mb-1214-1m-byok.conf strixfold ./first_light.sh down' >> $L 2>&1
for h in 100.78.2.50 100.102.141.104; do $SSH ops@$h 'systemctl --user start halogen'; done
sleep 120
for h in 100.78.2.50 100.102.141.104; do log "restore $h: $(curl -s -m5 http://$h:8731/health | python3 -c 'import json,sys;d=json.load(sys.stdin);print(d.get("version"),d.get("slots"),d.get("context"),d.get("kv_pool_positions"))' 2>&1)"; done
log "WINDOW3 END: Halogen restored"
