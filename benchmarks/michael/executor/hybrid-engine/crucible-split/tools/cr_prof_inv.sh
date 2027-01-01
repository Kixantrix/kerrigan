#!/bin/bash
# usage: MB_SPLIT_LAYERS=.. cr_prof.sh LABEL -> rocprofv3 kernel+memcpy trace of crucible-split serving one N=4 conc run
L=$1; OUT=$HOME/nc/hybrid/prof/$L; rm -rf $OUT; mkdir -p $OUT
PLUGIN=${PLUGIN:-$HOME/nc/hybrid/src/crsplit/build-inv/lib/libcrucible_nemochonk.so}
export XDG_RUNTIME_DIR=/run/user/1000
python3 ~/nc/mb_guard.py check --backend crucible --igpu-gib 55 --dgpu-gib 31 || exit 1
systemctl --user stop cr-split cr-prof 2>/dev/null; for i in $(seq 60); do podman container exists crucible-split || break; sleep 2; done
sync; echo 3 | sudo -n tee /proc/sys/vm/drop_caches >/dev/null; ~/nc/ttm_drain.sh >/dev/null; systemctl --user reset-failed cr-prof 2>/dev/null
systemd-run --user --unit cr-prof -p KillSignal=SIGINT podman run --rm --name crucible-split --network host --device /dev/kfd --device /dev/dri \
  --group-add keep-groups --shm-size=4g --ulimit memlock=-1:-1 --cap-drop=ALL --security-opt no-new-privileges --security-opt seccomp=unconfined \
  -e HIP_VISIBLE_DEVICES=0,1 -e MB_SPLIT_INVERT=1 -e MB_SPLIT_LAYERS=$MB_SPLIT_LAYERS -e MB_SPLIT_DEV=1 $CR_EXTRA_ENV -e CRUCIBLE_NO_UPDATE_CHECK=1 -e CRUCIBLE_PLE_HOST=1 -e CRUCIBLE_CONTAINER_OPEN_BIND=1 -e HOME=/out -e TMPDIR=/out -w /out \
  -v $HOME/nc/hybrid/crucible-opt/crucible:/opt/crucible:ro,Z -v $PLUGIN:/opt/crucible/lib/crucible/libcrucible_nemochonk.so:ro,Z \
  -v /srv/models/nemochonk-hf:/models:ro,Z -v /srv/models/nemochonk-k54:/trunk:ro,Z -v $OUT:/out:Z \
  --entrypoint rocprofv3 localhost/strixfold-rocm:latest --kernel-trace --memory-copy-trace --output-format csv -d /out -o run -- \
  /opt/crucible/bin/crucible serve /models --trunk /trunk --host 127.0.0.1 --port 8790 --temperature 1.0 --top-p 1.0 --min-p 0.005 ${CR_SERVE_ARGS:---ctx 262144 --streams 4 --no-vision --conversation-cache-mib 512 --memory-reserve-gib 1}
for i in $(seq 300); do curl -s -m3 http://127.0.0.1:8790/v1/models | grep -q nemochonk && break; systemctl --user is-active -q cr-prof || break; sleep 5; done
U=http://127.0.0.1:8790/v1; M=nemochonk-nano-95b-a7b-preview
python3 ~/nc/conc_bench.py $U $M ${N:-4} none 64 > /dev/null
date -u +%s.%N > $OUT/window_start
if [ -n "$PREFILL_WORDS" ]; then python3 ~/nc/prefill_probe.py $U $PREFILL_WORDS | tee $OUT/conc.json; else python3 ~/nc/conc_bench.py $U $M ${N:-4} none 256 | tee $OUT/conc.json; fi
date -u +%s.%N > $OUT/window_end
podman kill -s INT crucible-split >/dev/null; for i in $(seq 120); do podman container exists crucible-split || break; sleep 2; done
find $OUT -name "*.csv" | xargs ls -la
