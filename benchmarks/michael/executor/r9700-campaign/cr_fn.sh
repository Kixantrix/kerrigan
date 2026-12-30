#!/bin/bash
# usage: cr_serve.sh [extra crucible serve args...] -> unit cr-fn, container crucible-fn, Flash-Next on the ai-02 iGPU (HIP device 1), :8790
systemctl --user stop cr-fn 2>/dev/null; for i in $(seq 60); do podman container exists crucible-fn || break; sleep 2; done; systemctl --user reset-failed cr-fn 2>/dev/null
ARGS="/models --host 0.0.0.0 --port 8790  $*"
echo "$(date -u +%FT%TZ) crucible v0.63.0 $ARGS" >> ~/nc/cr-serve-history.log
systemd-run --user --unit cr-fn -p KillSignal=SIGINT podman run --rm --name crucible-fn --network host --device /dev/kfd --device /dev/dri \
  --group-add keep-groups --shm-size=4g --ulimit memlock=-1:-1 --cap-drop=ALL --security-opt no-new-privileges --security-opt seccomp=unconfined \
  -e HIP_VISIBLE_DEVICES=1 -v /srv/models/flashnext-exl3:/models:ro,Z \
  ghcr.io/jaedync/crucible-strix-halo:v0.63.0 $ARGS
for i in $(seq 200); do curl -s -m3 http://100.102.141.104:8790/v1/models | grep -q flash && break; systemctl --user is-active -q cr-fn || break; sleep 5; done
curl -s -m3 localhost:8790/v1/models | head -c 300; echo
