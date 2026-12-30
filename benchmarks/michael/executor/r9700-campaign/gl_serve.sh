#!/bin/bash
# usage: gl_serve.sh hip|vulkan [extra args...]  -> systemd user unit gl-llama, Glimmer 1.5 on the R9700 only, :8750
RT=$1; shift
systemctl --user stop gl-llama 2>/dev/null; for i in $(seq 60); do podman container exists gl-llama || break; sleep 2; done; systemctl --user reset-failed gl-llama 2>/dev/null
M=/m/Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf; DR=/m/dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf
if [ "$RT" = vulkan ]; then DEV=Vulkan0; else DEV=ROCm0; fi
ARGS="-m $M --alias muse-glimmer-1.5 --device $DEV -ngl 999 -fa on --jinja --metrics --host 0.0.0.0 --port 8750 --temp 1.0 --top-p 0.95 --top-k 64 $*"
echo "$(date -u +%FT%TZ) $RT $ARGS" >> ~/nc/gl-serve-history.log
if [ "$RT" = vulkan ]; then
  systemd-run --user --unit gl-llama -p KillSignal=SIGINT podman run --rm --name gl-llama --network host --device /dev/dri --group-add keep-groups -v /srv/models/glimmer15:/m:ro,Z ghcr.io/ggml-org/llama.cpp:server-vulkan $ARGS
else
  systemd-run --user --unit gl-llama -p KillSignal=SIGINT podman run --rm --name gl-llama --network host --device /dev/kfd --device /dev/dri --group-add keep-groups --security-opt seccomp=unconfined -v $HOME/nc:/w:Z -v /srv/models/glimmer15:/m:ro,Z -e LD_LIBRARY_PATH=/w/llama.cpp/build-hip2/bin localhost/strixfold-rocm:latest /w/llama.cpp/build-hip2/bin/llama-server $ARGS
fi
for i in $(seq 120); do curl -s -m3 localhost:8750/health | grep -q ok && break; systemctl --user is-active -q gl-llama || break; sleep 3; done
curl -s -m3 localhost:8750/health; echo
