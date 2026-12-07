#!/bin/bash
# usage: home_window.sh ROOT_ALIAS TASKS_FILE HOST NAMESPACE HOURS RUNTIME_LABEL QUANT MODEL PROBE SAFETY_ALIAS
set -u
F=/Users/mvh/.copilot/session-state/aedc6f27-7928-4104-92d4-6bd71919d020/files; C=$F/controllers
S=/Users/mvh/.copilot/session-state/a45ee9a4-394e-4af7-afba-d8f78ae19672/files/local-mxc
ALIAS=$1 TASKS=$2 HOST=$3 NS=$4 HOURS=$5 RT=$6 Q=$7 MODEL=$8 PROBE=$9 SAFE=${10}
cd ${MB_CLIENT_DIR:-$F/native-dev}
GH=$HOME/.colima/mbench/docker.sock; docker -H unix://$GH info >/dev/null 2>&1 || GH=$HOME/.colima/default/docker.sock  # grading host: mbench profile when running
export DOCKER_HOST=unix://$GH DOCKER_CONFIG=$S/docker-buildkit-v10 MB_LOCAL_TASKS=$TASKS PYTHONPATH=.:$C
NOW=$(python3 -c "import time;print(int(time.time()*1000))"); START=$((NOW+${MB_LEAD_MS:-300000})); END=$((START+HOURS*3600000))
python3 $C/make_condition_home.py $START $END /tmp/$ALIAS-condition.json $HOST ${MB_PORT:-8000} $MODEL $PROBE "$RT" "$Q" $NS || exit 1
P=$S/validation-venv/bin/python
$P $C/remote_window_controller.py prepare --root $S/$ALIAS --owned $S --condition /tmp/$ALIAS-condition.json --safety $S/$SAFE/safety.json || { echo "prepare failed"; exit 1; }
/usr/bin/caffeinate -i $P $C/remote_window_controller.py run --root $S/$ALIAS; echo "run exit $?"
if [ "${MB_DEFER_FINALIZE:-0}" = 1 ]; then echo "finalize deferred (MB_DEFER_FINALIZE=1)"; else $P $C/remote_window_controller.py finalize --root $S/$ALIAS; echo "finalize exit $?"; fi
