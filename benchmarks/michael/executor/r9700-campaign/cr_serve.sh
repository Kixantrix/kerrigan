#!/bin/bash
# usage: cr_serve.sh [extra crucible serve args...] -> unit cr-nano, container crucible-nano, Nano on the ai-02 iGPU (HIP device 1), :8790
systemctl --user stop cr-nano 2>/dev/null; for i in $(seq 60); do podman container exists crucible-nano || break; sleep 2; done; sync; echo 3 | sudo -n tee /proc/sys/vm/drop_caches >/dev/null; systemctl --user reset-failed cr-nano 2>/dev/null
ARGS="/models --trunk /trunk --host 0.0.0.0 --port 8790 --temperature 1.0 --top-p 1.0 --min-p 0.005 $*"
echo "$(date -u +%FT%TZ) crucible v0.63.0 $ARGS" >> ~/nc/cr-serve-history.log
systemd-run --user --unit cr-nano -p KillSignal=SIGINT podman run --rm --name crucible-nano --network host --device /dev/kfd --device /dev/dri \
  --group-add keep-groups --shm-size=4g --ulimit memlock=-1:-1 --cap-drop=ALL --security-opt no-new-privileges --security-opt seccomp=unconfined \
  -e HIP_VISIBLE_DEVICES=1 -v /srv/models/nemochonk-hf:/models:ro,Z -v /srv/models/nemochonk-k54:/trunk:ro,Z \
  ghcr.io/jaedync/crucible-strix-halo:v0.63.0 $ARGS
for i in $(seq 200); do curl -s -m3 http://100.102.141.104:8790/v1/models | grep -q nemochonk && break; systemctl --user is-active -q cr-nano || break; sleep 5; done
curl -s -m3 localhost:8790/v1/models | head -c 300; echo
