#!/bin/bash
SRC=${1:-crsplit}; B=${2:-build}
podman run --rm --name mb-crbuild-$SRC -v $HOME/nc/hybrid/src:/s:Z --entrypoint bash localhost/strixfold-rocm:latest -c "
set -e
python3 -m pip install -q --break-system-packages --target /tmp/nj ninja >/dev/null 2>&1 || true
export PATH=/tmp/nj/bin:/s/cmake-3.31.6-linux-x86_64/bin:\$PATH PYTHONPATH=/tmp/nj
cd /s/$SRC
cmake -S . -B $B -G Ninja -DGPU_ARCH=gfx1151 -DCMAKE_BUILD_TYPE=Release -DROCM_PATH=/opt/rocm ${CMAKE_EXTRA} 2>&1 | tail -3
ninja -C $B -j ${JOBS:-16} crucible_plugin_nemochonk 2>&1 | grep -v \"^\[\" | grep -E -B2 -A12 \"error\" | head -80
ninja -C $B -j ${JOBS:-16} crucible_plugin_nemochonk 2>&1 | tail -3
ls -la $B/lib/libcrucible_nemochonk.so
"
