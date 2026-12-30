#!/bin/bash
cd ~/nc; DFL="--model-draft /m/dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf --spec-type draft-dflash --spec-draft-n-max 15 -ngld 999"
run(){ label=$1; rt=$2; shift 2
  ./gl_serve.sh $rt "$@" > /dev/null; sleep 3
  r=$(python3 gl_bench.py 2>&1 | tail -1); case "$r" in "{"*) ;; *) r="\"$(echo "$r" | tr -d '"' | cut -c1-200)\"";; esac
  echo "{\"label\":\"$label\",\"rt\":\"$rt\",\"args\":\"$*\",\"result\":$r}" >> gl-sweep.jsonl; }
run hip-dflash hip -c 65536 -np 1 $DFL -devd ROCm0
run hip-nodraft hip -c 65536 -np 1
run vk-dflash vulkan -c 65536 -np 1 $DFL -devd Vulkan0
run vk-nodraft vulkan -c 65536 -np 1
systemctl --user stop gl-llama; echo '{"label":"GL SWEEP DONE"}' >> gl-sweep.jsonl
