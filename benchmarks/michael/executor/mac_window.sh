#!/bin/bash
# Mac native Inkling window: marker blocks home-strix Docker grading for the whole window (incl. release).
F=/Users/mvh/.copilot/session-state/aedc6f27-7928-4104-92d4-6bd71919d020/files; C=$F/controllers
S=/Users/mvh/.copilot/session-state/a45ee9a4-394e-4af7-afba-d8f78ae19672/files/local-mxc
ROOT=$1
echo "{\"root\":\"$ROOT\",\"at\":\"$(date -u +%FT%TZ)\"}" > $S/mac-window-active.json
trap 'rm -f $S/mac-window-active.json' EXIT
cd $F/native-mac
DOCKER_HOST=unix://$HOME/.colima/default/docker.sock MB_LOCAL_TASKS=local_tasks_v21.json PYTHONPATH=.:$C \
  /usr/bin/timeout $(( ${END_EPOCH:?} - $(date +%s) )) $S/validation-venv/bin/python $C/local_window_controller.py run --root $S/$ROOT; echo "run exit $?"
pgrep -fl "caffeinate -i -w" || echo "no caffeinate remains"
