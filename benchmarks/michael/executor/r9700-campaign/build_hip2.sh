set -e
uv venv -q -p /usr/local/bin/python3.13 /tmp/bv && uv pip install -q -p /tmp/bv/bin/python cmake ninja
export PATH=/tmp/bv/bin:/opt/rocm/bin:$PATH
cd /w/llama.cpp
HIPCXX=$(hipconfig -l)/clang HIP_PATH=$(hipconfig -R) cmake -S . -B build-hip2 -G Ninja -DGGML_HIP=ON -DAMDGPU_TARGETS="gfx1151;gfx1201" -DGGML_HIP_ROCWMMA_FATTN=OFF -DCMAKE_BUILD_TYPE=Release -DLLAMA_CURL=OFF -DLLAMA_BUILD_TESTS=OFF >/w/build-hip2.cfg.log 2>&1
cmake --build build-hip2 --target llama-server llama-bench llama-quantize llama-gguf -j 24 > /w/build-hip2.log 2>&1
ls -la build-hip2/bin
