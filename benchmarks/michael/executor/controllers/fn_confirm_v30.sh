#!/bin/bash
F=/Users/mvh/.copilot/session-state/aedc6f27-7928-4104-92d4-6bd71919d020/files; C=$F/controllers; L=$F/fn-byok.log
S=/Users/mvh/.copilot/session-state/a45ee9a4-394e-4af7-afba-d8f78ae19672/files/local-mxc; P=$S/validation-venv/bin/python
cd $F/native-v30
export DOCKER_HOST=unix://$HOME/.colima/mbench/docker.sock DOCKER_CONFIG=$S/docker-buildkit-v10 PYTHONPATH=. MB_BYOK_SAFETY=mbr5-v30-safety MB_BYOK_REPO=$F/native-v30
caffeinate -i timeout 43200 $P $C/byok_cohort.py mbr3-byok-v30-fn-ai01 halogen-qwen3.8-flash-next http://100.78.2.50:8731/v1 '*:8731' $C/local_tasks_current26_r5.json >> $L 2>&1
echo "CONFIRM END $?" >> $L
