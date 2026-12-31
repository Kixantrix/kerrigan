#!/bin/bash
# usage: MB_SPLIT_LAYERS=<spec|empty> [PLUGIN=path] cr_split.sh [extra serve args] -> unit cr-split, container crucible-split, :8790
# Crucible v0.63.0 server + mb-split plugin (crsplit build). iGPU = HIP 0, R9700 = HIP 1 (HIP_VISIBLE_DEVICES=1,0 on ai-02).
L=${MB_SPLIT_LAYERS:-}; PLUGIN=${PLUGIN:-$HOME/nc/hybrid/src/crsplit/build/lib/libcrucible_nemochonk.so}
DG=$(python3 -c "s=\"$L\";import re
n=0 if not s else (int(s) if s.isdigit() else sum((int(b)-int(a)+1) if b else 1 for a,b in re.findall(r\"(\d+)(?:-(\d+))?\",s)))
print(round(n*1.531+0.25,1))")
python3 ~/nc/mb_guard.py check --backend crucible --igpu-gib ${MB_IGPU_GIB:-80} --dgpu-gib $DG || { echo "mb_guard check refused"; exit 1; }
systemctl --user stop cr-nano cr-split 2>/dev/null; for i in $(seq 60); do podman container exists crucible-split || podman container exists crucible-nano || break; sleep 2; done
sync; echo 3 | sudo -n tee /proc/sys/vm/drop_caches >/dev/null; ~/nc/ttm_drain.sh >/dev/null; systemctl --user reset-failed cr-split 2>/dev/null
ARGS="/models --trunk /trunk --host ${CR_HOST:-127.0.0.1} --port 8790 --temperature 1.0 --top-p 1.0 --min-p 0.005 $*"
echo "$(date -u +%FT%TZ) crucible v0.63.0+mb-split plugin=$(sha256sum $PLUGIN | cut -c1-12) MB_SPLIT_LAYERS=$L $ARGS" >> ~/nc/cr-serve-history.log
systemd-run --user --unit cr-split -p KillSignal=SIGINT podman run --rm --name crucible-split --network host --device /dev/kfd --device /dev/dri \
  --group-add keep-groups --shm-size=4g --ulimit memlock=-1:-1 --cap-drop=ALL --security-opt no-new-privileges --security-opt seccomp=unconfined \
  -e HIP_VISIBLE_DEVICES=1,0 -e MB_SPLIT_LAYERS=$L -e MB_SPLIT_DEV=${MB_SPLIT_DEV:-1} ${MB_SPLIT_SYNC:+-e MB_SPLIT_SYNC=1} ${MB_SPLIT_USE_LOCAL:+-e MB_SPLIT_USE_LOCAL=1} ${MB_SPLIT_SHADOW:+-e MB_SPLIT_SHADOW=$MB_SPLIT_SHADOW} ${MB_SPLIT_PROF:+-e MB_SPLIT_PROF=1} \
  -v $PLUGIN:/opt/crucible/lib/crucible/libcrucible_nemochonk.so:ro,Z \
  -v /srv/models/nemochonk-hf:/models:ro,Z -v /srv/models/nemochonk-k54:/trunk:ro,Z \
  ghcr.io/jaedync/crucible-strix-halo:v0.63.0 $ARGS
for i in $(seq 240); do curl -s -m3 http://${CR_HOST:-127.0.0.1}:8790/v1/models | grep -q nemochonk && break; systemctl --user is-active -q cr-split || break; sleep 5; done
curl -s -m3 http://${CR_HOST:-127.0.0.1}:8790/v1/models | head -c 200; echo
