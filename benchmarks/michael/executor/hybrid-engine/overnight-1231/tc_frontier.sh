#!/bin/bash
# Track C: Nano KV capacity frontier on the ai-02 iGPU (Crucible v0.63.0, --fit off: a layout that does not fit exits 4).
out=~/nc/tc-frontier.jsonl
for cfg in "1 1048576" "2 1048576" "4 524288" "4 1048576" "4 262144" "6 262144" "8 262144" "12 262144" "16 262144" "8 524288"; do
  set -- $cfg; s=$1; c=$2
  ~/nc/cr_serve.sh --ctx $c --streams $s --fit off >/dev/null 2>&1
  ready=$(curl -s -m3 http://127.0.0.1:8790/v1/models | grep -c nemochonk)
  st=$(systemctl --user show cr-nano -p ExecMainStatus --value)
  gtt=$(( $(cat /sys/class/drm/card2/device/mem_info_gtt_used)/1048576 )); ma=$(awk "/MemAvailable/{print int(\$2/1024)}" /proc/meminfo)
  plan=$(journalctl --user -u cr-nano --no-pager -o cat | grep -E "positions|Sessions|fit|does not fit|exit|error|Error|KV|pool" | grep -v "GET /v1" | tail -6 | tr "\"" "'" | tr "\n" "|" | cut -c1-900)
  echo "{\"streams\":$s,\"ctx\":$c,\"ready\":$ready,\"exitStatus\":\"$st\",\"igpuGttMiB\":$gtt,\"memAvailableMiB\":$ma,\"log\":\"$plan\",\"t\":\"$(date -u +%FT%TZ)\"}" >> $out
  systemctl --user stop cr-nano; for i in $(seq 60); do podman container exists crucible-nano || break; sleep 2; done
done
echo "{\"done\":true}" >> $out
