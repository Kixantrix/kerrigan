#!/bin/bash
# Track A: Nano MXFP4 (ggml-org @f3fb9c7e), llama.cpp 2bbde6cd1 HIP, ai-01: ROCm0 = R9700, ROCm1 = iGPU. llama-bench pp2048/tg128,
# fa on, 2 reps, N=1 (no MTP in llama-bench). Expert placement by whole MoE layer (llama.cpp keeps all 512 experts of a layer in one tensor).
cd ~/nc/hybrid; out=ta-bench.jsonl
L13="3|4|5|7|8|9|10|12|13|14|15|17|18"; L15="3|4|5|7|8|9|10|12|13|14|15|17|18|19|20"
run(){ label=$1; shift; sync; echo 3 | sudo -n tee /proc/sys/vm/drop_caches >/dev/null
  r=$(timeout 2400 podman run --rm --device /dev/kfd --device /dev/dri --group-add keep-groups --security-opt seccomp=unconfined \
      -v $PWD/w:/w:Z -v $HOME/models/nano-gguf:/m:ro,Z --entrypoint /w/llama.cpp/build-hip2/bin/llama-bench localhost/strixfold-rocm:latest \
      -m /m/NemoChonk-Nano-95B-A7B-Preview-MXFP4.gguf -p 2048 -n 128 -r 2 -fa on -o jsonl "$@" 2>ta-$label.err)
  python3 - "$label" "$*" "$r" ta-$label.err >> $out <<'PY'
import json, sys, re
label, args, out, err = sys.argv[1:5]
rows = [json.loads(l) for l in out.splitlines() if l.startswith("{")]
e = [l for l in open(err, errors="replace").read().splitlines() if re.search(r"error|fail|out of memory", l, re.I)][-2:]
print(json.dumps({"label": label, "args": args, "rows": rows, "err": e}))
PY
}
run A0-igpu-only -dev ROCm1 -ngl 99
run A1-trunk-r9700-experts-igpu -dev ROCm0/ROCm1 -ngl 99 -ts 1/0 -ot "ffn_(up|down)_exps=ROCm1"
run A2-trunk+13L-experts-r9700 -dev ROCm0/ROCm1 -ngl 99 -ts 1/0 -ot "blk\.($L13)\.ffn_(up|down)_exps=ROCm0;ffn_(up|down)_exps=ROCm1"
run A3-trunk+15L-experts-r9700 -dev ROCm0/ROCm1 -ngl 99 -ts 1/0 -ot "blk\.($L15)\.ffn_(up|down)_exps=ROCm0;ffn_(up|down)_exps=ROCm1"
echo '{"label":"DONE"}' >> $out
