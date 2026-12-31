#!/bin/bash
# Track C depth: Crucible Nano 4 x 1,048,576 (fit off) on the ai-02 iGPU; context-depth probe (retrieval + code-edit) at
# 32K..~1M, sequential; 2 s GTT/MemAvailable sampler; Crucible turn records (cache_bytes, prefill/decode) from its log.
cd ~/nc; ~/nc/cr_serve.sh --ctx 1048576 --streams 4 --fit off >/dev/null 2>&1
( while true; do echo "{\"t\":$(date +%s),\"gttMiB\":$(( $(cat /sys/class/drm/card2/device/mem_info_gtt_used)/1048576 )),\"memAvailMiB\":$(awk "/MemAvailable/{print int(\$2/1024)}" /proc/meminfo)}"; sleep 2; done ) > tc-gtt.jsonl & S=$!
python3 context_depth_probe.py tc-depth http://127.0.0.1:8790/v1 nemochonk-nano-95b-a7b-preview --depths 32768,131072,262144,524288,1000000 --timeout 3600 > tc-depth.log 2>&1
kill $S; journalctl --user -u cr-nano --no-pager -o cat | grep "^crucible_turn" > tc-depth-turns.jsonl
echo "{\"done\":true}" >> tc-gtt.jsonl
