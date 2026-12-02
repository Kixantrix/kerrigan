#!/bin/bash
# usage: home_sweep.sh ALIAS_PREFIX HOST MODEL PROBE SAFETY RUNTIME QUANT  (levels 1 2 4 8, frozen 8-task subset)
set -u
F=/Users/mvh/.copilot/session-state/aedc6f27-7928-4104-92d4-6bd71919d020/files; C=$F/controllers
S=/Users/mvh/.copilot/session-state/a45ee9a4-394e-4af7-afba-d8f78ae19672/files/local-mxc
A=$1 HOST=$2 MODEL=$3 PROBE=$4 SAFE=$5 RT=$6 Q=$7
cd ${MB_CLIENT_DIR:-$F/native-conc}
GH=$HOME/.colima/mbench/docker.sock; docker -H unix://$GH info >/dev/null 2>&1 || GH=$HOME/.colima/default/docker.sock  # grading host: mbench profile when running
export DOCKER_HOST=unix://$GH DOCKER_CONFIG=$S/docker-buildkit-v10 MB_LOCAL_TASKS=local_tasks_sweep8.json PYTHONPATH=.:$C
P=$S/validation-venv/bin/python
for N in ${MB_LEVELS:-1 2 4 8}; do
  NOW=$(python3 -c "import time;print(int(time.time()*1000))"); START=$((NOW+240000)); END=$((START+${MB_LEVEL_HOURS:-4}*3600000))
  MB_SWEEP_STREAMS=$N python3 $C/make_condition_home.py $START $END /tmp/$A-n$N.json $HOST ${MB_PORT:-8000} $MODEL $PROBE "$RT" "$Q" $A-n$N || exit 1
  $P $C/remote_window_controller.py prepare --root $S/$A-n$N --owned $S --condition /tmp/$A-n$N.json --safety $S/$SAFE/safety.json || { echo "prepare n$N failed"; exit 1; }
  $P $C/remote_window_controller.py run-parallel --root $S/$A-n$N --streams $N; echo "level n$N exit $?"
  [ -e $S/$A-n$N/stopped.json ] && { echo "stopped at n$N"; break; }
done
[ "${MB_DEFER_FINALIZE:-0}" = 1 ] && { echo "finalize deferred (MB_DEFER_FINALIZE=1)"; exit 0; }
for N in ${MB_LEVELS:-1 2 4 8}; do [ -e $S/$A-n$N/release.json ] && $P $C/remote_window_controller.py finalize --root $S/$A-n$N >/dev/null; echo "finalize n$N $?"; done
