#!/bin/bash
# Crucible Nano (iGPU, 4 x 262144, MTP default on) conc_bench N=1/N=4, same client as Track A llama.cpp runs; effort none and high.
cd ~/nc; ~/nc/cr_serve.sh --ctx 262144 --streams 4 >/dev/null 2>&1
for e in none high; do for n in 1 4; do r=$(timeout 1800 python3 conc_bench.py http://127.0.0.1:8790/v1 nemochonk-nano-95b-a7b-preview $n $e 512 1500); echo "{\"engine\":\"crucible\",\"effort\":\"$e\",\"result\":$r}" >> cr-conc.jsonl; done; done
