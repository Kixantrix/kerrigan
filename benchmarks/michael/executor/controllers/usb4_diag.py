"""USB4 thunderbolt_net diagnosis: one iperf3 measurement set (P=1/4, both directions) with per-core CPU and IRQ/softirq
deltas on both boxes. Usage: usb4_diag.py <label> <outdir>. Server: iperf3 -s on ai-02 (10.40.0.1); client ai-01."""
import json
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

SSH = ["ssh", "-i", str(Path.home() / ".ssh/homelab_ed25519"), "-o", "BatchMode=yes"]
HOSTS = {"ai-01": "ops@ai-01", "ai-02": "ops@ai-02"}
SERVER_IP = "10.40.0.1"
SECONDS = 22


def sh(host, cmd, timeout=60):
    return subprocess.run(SSH + [HOSTS[host], cmd], capture_output=True, text=True, timeout=timeout).stdout


def snapshot(host):
    out = sh(host, "grep -E 'thunderbolt' /proc/interrupts; echo ===; grep -E 'NET_RX|NET_TX' /proc/softirqs; echo ===;"
                   " cat /sys/class/net/thunderbolt0/statistics/{rx_missed_errors,rx_dropped,rx_errors,tx_dropped,"
                   "tx_errors}; echo ===; nstat -az TcpRetransSegs | tail -1")
    irq, soft, stats, retr = out.split("===\n")
    irqs = {}
    for line in irq.strip().splitlines():
        parts = line.split()
        irqs[parts[0].rstrip(":")] = [int(x) for x in parts[1:] if x.isdigit()]
    softs = {}
    for line in soft.strip().splitlines():
        parts = line.split()
        softs[parts[0].rstrip(":")] = [int(x) for x in parts[1:]]
    names = ["rx_missed_errors", "rx_dropped", "rx_errors", "tx_dropped", "tx_errors"]
    return {"irq": irqs, "softirq": softs, "stats": dict(zip(names, map(int, stats.split()))),
            "retrans": int(retr.split()[1])}


def delta(a, b):
    d = {"irq": {k: [y - x for x, y in zip(a["irq"][k], b["irq"][k])] for k in b["irq"] if k in a["irq"]},
         "softirq": {k: [y - x for x, y in zip(a["softirq"][k], b["softirq"][k])] for k in b["softirq"]},
         "stats": {k: b["stats"][k] - a["stats"][k] for k in b["stats"]},
         "retrans": b["retrans"] - a["retrans"]}
    d["irq"] = {k: v for k, v in d["irq"].items() if sum(v)}
    return d


def mpstat(host, store):
    out = sh(host, f"LC_ALL=C mpstat -P ALL 1 {SECONDS - 1}", timeout=SECONDS + 30)
    cores = {}
    for line in out.splitlines():
        p = line.split()
        if len(p) >= 12 and p[0] == "Average:" and p[1] != "CPU":
            # Average: CPU %usr %nice %sys %iowait %irq %soft %steal %guest %gnice %idle
            cores[p[1]] = {"usr": float(p[2]), "sys": float(p[4]), "irq": float(p[6]), "soft": float(p[7]),
                           "idle": float(p[11])}
    store[host] = cores


def measure(parallel, reverse):
    before = {h: snapshot(h) for h in HOSTS}
    cpu = {}
    threads = [threading.Thread(target=mpstat, args=(h, cpu)) for h in HOSTS]
    for t in threads:
        t.start()
    time.sleep(0.5)
    raw = sh("ai-01", f"iperf3 -J -c {SERVER_IP} -t {SECONDS - 2} -P {parallel} {'-R' if reverse else ''}",
             timeout=SECONDS + 30)
    for t in threads:
        t.join()
    after = {h: snapshot(h) for h in HOSTS}
    result = json.loads(raw)
    gbps = result["end"]["sum_received"]["bits_per_second"] / 1e9
    busiest = {h: max(((c, v) for c, v in cpu.get(h, {}).items() if c != "all"),
                      key=lambda cv: 100 - cv[1]["idle"], default=None) for h in HOSTS}
    return {"parallel": parallel, "direction": "ai02->ai01" if reverse else "ai01->ai02", "gbps": round(gbps, 2),
            "retransIperf": result["end"]["sum_sent"].get("retransmits"),
            "busiestCore": {h: (b and {"cpu": b[0], **b[1]}) for h, b in busiest.items()},
            "delta": {h: delta(before[h], after[h]) for h in HOSTS}, "cpu": cpu}


def main():
    label, outdir = sys.argv[1], Path(sys.argv[2])
    outdir.mkdir(parents=True, exist_ok=True)
    state = {h: sh(h, "ip -br link show thunderbolt0; ethtool -k thunderbolt0 2>&1 | grep -E "
                      "'segmentation|receive-offload|scatter|checksumming'; cat /sys/class/net/thunderbolt0/queues/"
                      "rx-0/rps_cpus /sys/class/net/thunderbolt0/queues/tx-0/xps_cpus 2>&1;"
                      " cat /sys/devices/system/cpu/cpu0/cpufreq/{scaling_governor,energy_performance_preference}"
                      " /sys/firmware/acpi/platform_profile /sys/module/pcie_aspm/parameters/policy 2>&1") for h in HOSTS}
    runs = []
    for p in (1, 4):
        for r in (False, True):
            runs.append(measure(p, r))
            print(label, runs[-1]["parallel"], runs[-1]["direction"], runs[-1]["gbps"], "Gb/s",
                  {h: b and (b["cpu"], round(100 - b["idle"]), b["soft"]) for h, b in runs[-1]["busiestCore"].items()},
                  flush=True)
            time.sleep(2)
    (outdir / f"{label}.json").write_text(json.dumps({"label": label, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ",
        time.gmtime()), "state": state, "runs": runs}, indent=1))


if __name__ == "__main__":
    main()
