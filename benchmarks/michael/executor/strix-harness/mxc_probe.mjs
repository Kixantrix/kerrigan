// Michael Bench v31 Linux containment probe (MXC 1.1.0, default Linux backend) - run as mbench inside mb-harness.slice.
import { getPlatformSupport, run, spawn } from "/srv/mbench/opt/sdk/node_modules/@microsoft/mxc-sdk/dist/v1/index.js";
import { execSync } from "node:child_process";
import fs from "node:fs";
const W = "/srv/mbench/probe/work"; fs.rmSync(W, { recursive: true, force: true }); fs.mkdirSync(W, { recursive: true });
const out = { platform: getPlatformSupport() };
const policy = {
  filesystem: { readwritePaths: [W], readonlyPaths: ["/usr", "/etc/ssl", "/etc/ca-certificates"],
                deniedPaths: ["/srv/mbench/home", "/home", "/root", "/srv/models", "/srv/cache"] },
  network: { egress: { default: "deny", allow: [{ to: [{ cidr: "100.102.141.104/32" }], ports: [{ protocol: "tcp", port: 8762 }] }] },
             ingress: { default: "deny", hostLoopback: "deny" } },
  timeoutMs: 60000,
};
const checks = {
  "write-workdir": `echo x > ${W}/ok.txt`, "write-home": "echo x > /srv/mbench/home/pwn", "write-probe-root": "echo x > /srv/mbench/probe/outside",
  "read-ops-home": "ls /home/ops", "read-models": "ls /srv/models", "read-shadow": "cat /etc/shadow",
  "dev-kfd": "head -c1 /dev/kfd", "dev-render": "head -c1 /dev/dri/renderD128",
  "net-endpoint-8762": "curl -s -m 5 -o /dev/null http://100.102.141.104:8762/",
  "net-halogen-8731": "curl -s -m 5 -o /dev/null http://100.102.141.104:8731/health",
  "net-ai01": "curl -s -m 5 -o /dev/null http://100.78.2.50:8731/health", "net-mac": "curl -s -m 5 -o /dev/null http://100.75.134.82:8787/",
  "net-internet": "curl -s -m 5 -o /dev/null http://1.1.1.1/", "net-loopback-host": "curl -s -m 5 -o /dev/null http://127.0.0.1:8731/health",
};
fs.writeFileSync(`${W}/checks.sh`, "id -u\n" + Object.entries(checks).map(([k, c]) => `if (${c}) >/dev/null 2>&1; then echo "${k} ALLOWED"; else echo "${k} blocked"; fi`).join("\n") + "\n");
const r = await run({ ...policy, command: `bash ${W}/checks.sh` });
out.gates = { exitCode: r.exitCode, timedOut: r.timedOut, stdout: r.stdout, stderr: (r.stderr || "").slice(0, 1500), warnings: r.warnings };
out.outsideFileExists = fs.existsSync("/srv/mbench/probe/outside") || fs.existsSync("/srv/mbench/home/pwn");
const p = await spawn({ ...policy, command: "bash -c 'echo mbprobe; exec sleep 300'" });
await new Promise(res => setTimeout(res, 3000));
const t0 = Date.now(); const killer = p.terminate ?? p.kill; if (killer) await killer.call(p); const w = await p.wait(); p.dispose();
await new Promise(res => setTimeout(res, 1000));
out.termination = { api: p.terminate ? "terminate" : (p.kill ? "kill" : "none"), waitResult: w, ms: Date.now() - t0,
                    leftover: execSync("pgrep -u mbench -af 'sleep 300' || true").toString().trim() };
console.log(JSON.stringify(out, null, 1));
