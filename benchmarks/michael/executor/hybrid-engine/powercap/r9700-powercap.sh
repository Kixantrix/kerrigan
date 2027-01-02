#!/bin/bash
# Set the R9700 (PCI 1002:7551, gfx1201) board power cap for the deployed Nano split. User decision 2027-01-02:
# 210 W (~-3% decode, ~-50 W). Never fails the boot: on any error it logs and exits 0.
CAP_W=${1:-210}
for dev in /sys/bus/pci/devices/*; do
  [ "$(cat $dev/vendor 2>/dev/null)" = 0x1002 ] && [ "$(cat $dev/device 2>/dev/null)" = 0x7551 ] || continue
  for h in $dev/hwmon/hwmon*; do
    [ -w "$h/power1_cap" ] || continue
    for try in 1 2 3 4 5; do
      if echo $((CAP_W * 1000000)) > "$h/power1_cap" 2>/dev/null; then
        echo "r9700-powercap: $dev $h power1_cap=$(( $(cat $h/power1_cap) / 1000000 )) W"; exit 0
      fi
      echo "r9700-powercap: write failed (attempt $try, likely EBUSY), retrying in 3 s"; sleep 3
    done
    echo "r9700-powercap: could not set $CAP_W W on $h; leaving $(( $(cat $h/power1_cap) / 1000000 )) W"; exit 0
  done
done
echo "r9700-powercap: no R9700 (1002:7551) hwmon found; nothing set"; exit 0
