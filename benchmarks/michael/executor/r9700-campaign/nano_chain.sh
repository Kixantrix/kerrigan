#!/bin/bash
# Glimmer (Paiton, ai-02 R9700, 240 W) Copilot CLI BYOK v30 8-task: low, medium, then N=4 concurrent (low). Run under caffeinate -i.
F=/Users/mvh/.copilot/session-state/aedc6f27-7928-4104-92d4-6bd71919d020/files; C=$F/controllers; L=$F/nano-byok.log
S=/Users/mvh/.copilot/session-state/a45ee9a4-394e-4af7-afba-d8f78ae19672/files/local-mxc; P=$S/validation-venv/bin/python
log(){ echo "$(date -u +%FT%TZ) $*" >> $L; }
cd $F/native-v30
export DOCKER_HOST=unix://$HOME/.colima/mbench/docker.sock DOCKER_CONFIG=$S/docker-buildkit-v10 PYTHONPATH=. MB_BYOK_SAFETY=mbr5-v30-safety MB_BYOK_REPO=$F/native-v30
log "START low"; timeout 21600 $P $C/byok_cohort.py mbr6-tune-byok-v30-nano-crucible-low nemochonk-nano-95b-a7b-preview http://100.102.141.104:8771/v1 "*:8771" $C/local_tasks_sweep8.json >> $L 2>&1
log "START high"; timeout 21600 $P $C/byok_cohort.py mbr6-tune-byok-v30-nano-crucible-high nemochonk-nano-95b-a7b-preview http://100.102.141.104:8772/v1 "*:8772" $C/local_tasks_sweep8.json >> $L 2>&1
log "nano done"
log "START glimmer full26 low"
timeout 43200 $P $C/byok_cohort.py mbr3-byok-v30-glimmer-r9700-low glimmer http://100.102.141.104:8761/v1 '*:8761' $C/local_tasks_current26_r5.json >> $F/gl-r9700-full26.log 2>&1
log "SWAP iGPU to Crucible Flash-Next"
ssh -i $HOME/.ssh/homelab_ed25519 -o BatchMode=yes ops@ai-02 'systemctl --user stop cr-nano; sleep 5; sync; echo 3 | sudo -n tee /proc/sys/vm/drop_caches >/dev/null; ~/nc/cr_fn.sh --ctx 262144 --streams 4 --allowed-host 100.102.141.104:8790 >/dev/null; systemctl --user reset-failed ep-fn 2>/dev/null; systemd-run --user --unit ep-fn python3 ~/nc/effort_proxy.py 0.0.0.0:8781 100.102.141.104:8790 none qwen3.8-flash-next' >> $L 2>&1
log "START flashnext crucible 8-task"
timeout 21600 $P $C/byok_cohort.py mbr6-tune-byok-v30-flashnext-crucible qwen3.8-flash-next http://100.102.141.104:8781/v1 '*:8781' $C/local_tasks_sweep8.json >> $L 2>&1
log "NANO+GLIMMER+FN CHAIN END"
