#!/bin/bash
# Glimmer (Paiton, ai-02 R9700, 240 W) Copilot CLI BYOK v30 8-task: low, medium, then N=4 concurrent (low). Run under caffeinate -i.
F=/Users/mvh/.copilot/session-state/aedc6f27-7928-4104-92d4-6bd71919d020/files; C=$F/controllers; L=$F/gl-r9700-byok.log
S=/Users/mvh/.copilot/session-state/a45ee9a4-394e-4af7-afba-d8f78ae19672/files/local-mxc; P=$S/validation-venv/bin/python
log(){ echo "$(date -u +%FT%TZ) $*" >> $L; }
cd $F/native-v30
export DOCKER_HOST=unix://$HOME/.colima/mbench/docker.sock DOCKER_CONFIG=$S/docker-buildkit-v10 PYTHONPATH=. MB_BYOK_SAFETY=mbr5-v30-safety MB_BYOK_REPO=$F/native-v30
log "START low"; timeout 21600 $P $C/byok_cohort.py mbr6-tune-byok-v30-glimmer-r9700-low glimmer http://100.102.141.104:8761/v1 '*:8761' $C/local_tasks_sweep8.json >> $L 2>&1
log "START medium"; timeout 21600 $P $C/byok_cohort.py mbr6-tune-byok-v30-glimmer-r9700-medium glimmer http://100.102.141.104:8762/v1 '*:8762' $C/local_tasks_sweep8.json >> $L 2>&1
log "START N=4 low"
for i in 0 1 2 3; do timeout 21600 $P $C/byok_cohort.py mbr6-tune-byok-v30-glimmer-r9700-low-n4 glimmer http://100.102.141.104:8761/v1 '*:8761' $C/sweep8_n4_$i.json >> $F/gl-r9700-n4-$i.log 2>&1 & done; wait
log "CHAIN END"
