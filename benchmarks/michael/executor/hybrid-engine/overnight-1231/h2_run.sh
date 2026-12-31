#!/bin/bash
# H2: Nano routing counts (llama.cpp 2bbde6cd1 HIP, ggml-org MXFP4 GGUF @f3fb9c7e) on the ai-01 iGPU; teacher-forced
# Nano bench sessions, 12,000 tokens per trial, 16K windows; train/test split by task hash.
cd ~/nc/hybrid
for split in train test; do
  podman run --rm --device /dev/kfd --device /dev/dri --group-add keep-groups --security-opt seccomp=unconfined -e HIP_VISIBLE_DEVICES=1 \
    -v $PWD/w:/w:Z -v $HOME/models/nano-gguf:/m:ro,Z -v $PWD/h2corpus:/c:ro,Z -v $PWD:/o:Z localhost/strixfold-rocm:latest \
    /w/h2_route /m/NemoChonk-Nano-95B-A7B-Preview-MXFP4.gguf /o/h2-$split.json 12000 16384 $(ls h2corpus/$split | sed "s#^#/c/$split/#") > h2-$split.log 2>&1
done
echo done >> h2-test.log
