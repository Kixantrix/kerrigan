#!/bin/bash
# Run a Michael Bench harness command as mbench inside mb-harness.slice (ai-02), with the v31 environment, the 1 Hz
# recorder alongside (runs as ops), and the log on the loop image. usage: mb_run.sh NAME SERVER_CONTAINERS -- CMD...
NAME=$1; SERVERS=$2; shift 3
LOGD=/srv/mbench/logs; sudo -n install -d -o mbench -g mbench $LOGD
python3 ~/nc/mb_memrec.py $LOGD/memrec-$NAME.jsonl $SERVERS & REC=$!
sudo -n systemd-run --machine=mbench@ --user --wait --quiet --unit mb-$NAME \
  -E PATH=/srv/mbench/opt/docker:/srv/mbench/opt/bin:/usr/local/bin:/usr/bin:/bin \
  -E DOCKER_HOST=unix:///run/user/1001/podman/podman.sock -E PYTHONDONTWRITEBYTECODE=1 -E PYTHONPATH=/srv/mbench/repo \
  -E MB_BYOK_REPO=/srv/mbench/repo -E MB_OWNED=/srv/mbench/owned -E HOME=/srv/mbench/home \
  ${MB_ENV:+$(for e in $MB_ENV; do printf -- "-E %s " "$e"; done)} \
  -p WorkingDirectory=/srv/mbench/repo -p StandardOutput=append:$LOGD/$NAME.log -p StandardError=append:$LOGD/$NAME.log "$@"
rc=$?; kill $REC; echo "$(date -u +%FT%TZ) mb_run $NAME rc=$rc" | sudo -n tee -a $LOGD/runs.log; exit $rc
