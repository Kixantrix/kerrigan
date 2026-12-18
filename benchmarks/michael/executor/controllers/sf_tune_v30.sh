#!/bin/bash
F=/Users/mvh/.copilot/session-state/aedc6f27-7928-4104-92d4-6bd71919d020/files; C=$F/controllers; L=$F/strixfold/window.log
S=/Users/mvh/.copilot/session-state/a45ee9a4-394e-4af7-afba-d8f78ae19672/files/local-mxc; P=$S/validation-venv/bin/python
SSH="ssh -i $HOME/.ssh/homelab_ed25519 -o BatchMode=yes"; E=http://100.102.141.104:18080/v1
log(){ echo "$(date -u +%FT%TZ) $*" >> $L; }
for h in 100.78.2.50 100.102.141.104; do $SSH ops@$h 'systemctl --user stop halogen; systemctl --user is-active halogen' >> $L 2>&1; done
log "TUNE2 Halogen stopped both (BIOS 3.06)"
$SSH ops@100.78.2.50 'cd ~/tfp/deploy/current/tools/dsv41-hip && timeout 2400 podman exec -w $PWD -e TF_SERVE_CONF=/home/ops/tfp/run/conf/mb-1214-1m-byok.conf strixfold ./first_light.sh up > ~/tfp/first-light-1214-1m-byok-a3.log 2>&1; tail -2 ~/tfp/first-light-1214-1m-byok-a3.log' >> $L 2>&1
H=$(curl -s -m5 http://100.102.141.104:18080/health | head -c 160); log "BYOK conf up: $H"
case "$H" in *'"status": "ok"'*) ;; *) log "TUNE ABORT: server not healthy"; exit 3;; esac
for h in 100.78.2.50 100.102.141.104; do $SSH ops@$h 'rm -f /tmp/sfl.stop; systemd-run --user --unit sf-link-sampler bash -c "~/tfp/sf_link_sampler.sh ~/tfp/link-tune2-v30-$(hostname).tsv /tmp/sfl.stop"' >> $L 2>&1; done
log "TUNE v30 start (8-task subset, BYOK, parallel tools on, inline grading)"
cd $F/native-v30
export DOCKER_HOST=unix://$HOME/.colima/mbench/docker.sock DOCKER_CONFIG=$S/docker-buildkit-v10 PYTHONPATH=. MB_BYOK_SAFETY=mbr5-v30-safety MB_BYOK_REPO=$F/native-v30
caffeinate -i timeout 21600 $P $C/byok_cohort.py mbr5-tune2-byok-v30-sf1214 dsv41 $E '*:18080' $C/local_tasks_sweep8.json >> $L 2>&1
for h in 100.78.2.50 100.102.141.104; do $SSH ops@$h 'touch /tmp/sfl.stop'; done
log "TUNE v30 done"
