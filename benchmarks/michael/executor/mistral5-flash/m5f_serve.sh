#!/bin/bash
# Mistral 5 Flash (NemoChonk-Flash-422B-A24B, ds4 Q2_K "balanced" 147.41 GiB) on the ai-02 iGPU via DwarfStar (ds4) ROCm,
# SSD expert streaming (weights exceed GTT), embedded MTP, ds4 default Mistral sampling (T1.0/top_p 1.0/min_p 0.005).
# usage: m5f_serve.sh GGUF [extra ds4-server args...]  -> unit m5f, container ds4-m5f, :8800 (single sequence)
G=$1; shift
I=docker.io/kyuz0/strix-halo-ds4-toolbox@sha256:915067140c10fd0ef81ff9ca163633995067544c6bb2d10a7861708edfd91727
systemctl --user stop m5f 2>/dev/null; for i in $(seq 60); do podman container exists ds4-m5f || break; sleep 2; done; systemctl --user reset-failed m5f 2>/dev/null
sync; echo 3 | sudo -n tee /proc/sys/vm/drop_caches >/dev/null; mkdir -p /srv/cache/ds4-kv
ARGS="--rocm -m /m/$G --ctx ${M5F_CTX:-131072} --ssd-streaming --mtp --host 0.0.0.0 --port 8800 --kv-disk-dir /kv --kv-disk-space-mb 16384 $*"
echo "$(date -u +%FT%TZ) ds4 $I $ARGS" >> ~/nc/m5f-serve-history.log
systemd-run --user --unit m5f -p KillSignal=SIGINT podman run --rm --name ds4-m5f --network host --device /dev/kfd --device /dev/dri \
  --group-add keep-groups --security-opt seccomp=unconfined --ulimit memlock=-1:-1 -e HIP_VISIBLE_DEVICES=1 \
  -v /srv/models/m5flash-ds4:/m:ro,Z -v /srv/cache/ds4-kv:/kv:Z --entrypoint ds4-server $I $ARGS
for i in $(seq 240); do curl -s -m3 127.0.0.1:8800/v1/models | grep -q "\"id\"" && break; systemctl --user is-active -q m5f || break; sleep 5; done
curl -s -m3 127.0.0.1:8800/v1/models | head -c 300; echo
