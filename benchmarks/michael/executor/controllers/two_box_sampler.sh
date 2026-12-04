#!/bin/bash
# two_box_sampler.sh OUTDIR SECONDS : 1 Hz read-only telemetry on ai-01 and ai-02 (thunderbolt0 counters, amdgpu power/temp,
# MemAvailable, 1 ping to the peer over the USB4 link). One streaming ssh per box; finite duration.
OUT=$1; DUR=$2; mkdir -p $OUT
loop='end=$(( $(date +%s) + DUR )); for d in /sys/class/hwmon/hwmon*; do [ "$(cat $d/name)" = amdgpu ] && H=$d; done; N=/sys/class/net/thunderbolt0/statistics
while [ $(date +%s) -lt $end ]; do t=$(date +%s.%N); rtt=$(ping -c1 -W1 PEER 2>/dev/null | sed -n "s/.*time=\([0-9.]*\).*/\1/p")
echo "$t $(cat $N/rx_bytes) $(cat $N/tx_bytes) $(cat $N/rx_errors) $(cat $N/rx_dropped) $(cat $H/power1_average) $(cat $H/temp1_input) $(awk "/MemAvailable/{print \$2}" /proc/meminfo) ${rtt:-NA}"; sleep 1; done'
for pair in "ai01 100.78.2.50 10.44.0.2" "ai02 100.102.141.104 10.44.0.1"; do set -- $pair
  ssh -i ~/.ssh/homelab_ed25519 -o BatchMode=yes -o ConnectTimeout=5 -o ServerAliveInterval=30 ops@$2 "DUR=$DUR; $(echo "$loop" | sed "s/PEER/$3/")" > $OUT/$1.tsv 2> $OUT/$1.err &
done
echo "# columns: epoch rx_bytes tx_bytes rx_errors rx_dropped power_uW temp_mC memavail_kB rtt_ms" > $OUT/README
wait
