#!/bin/bash
# Read-only: require 3 consecutive samples of GPU busy 0 and power < 15 W on the box.
H=$1
for i in 1 2 3; do
  out=$(ssh -F /dev/null -i ~/.ssh/homelab_ed25519 -o UserKnownHostsFile=$HOME/.ssh/known_hosts -o BatchMode=yes -o ConnectTimeout=5 -o StrictHostKeyChecking=yes ops@$H 'for d in /sys/class/drm/card*/device; do [ "$(cat $d/vendor 2>/dev/null)" = 0x1002 ] || continue; echo "$(cat $d/hwmon/hwmon*/power1_average) $(cat $d/gpu_busy_percent)"; done') || exit 2
  set -- $out; [ "$2" = 0 ] && [ "$1" -lt 15000000 ] || { echo "busy: $out"; exit 1; }
  sleep 3
done
echo idle
