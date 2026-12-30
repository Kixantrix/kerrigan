// v31: Copilot CLI 1.0.115 linux-x64 offline inside MXC Bubblewrap as mbench (no model call).
import { run } from "/srv/mbench/opt/sdk/node_modules/@microsoft/mxc-sdk/dist/v1/index.js";
import fs from "node:fs";
const T = "/srv/mbench/probe/cli"; fs.rmSync(T, { recursive: true, force: true });
for (const p of ["home", "tmp", "cli", "cache", "task"]) fs.mkdirSync(`${T}/${p}`, { recursive: true });
const env = { HOME: `${T}/home`, TMPDIR: `${T}/tmp`, XDG_CACHE_HOME: `${T}/cache`, XDG_CONFIG_HOME: `${T}/cli`, COPILOT_HOME: `${T}/cli`,
  PATH: "/usr/bin:/bin", COPILOT_OFFLINE: "true", COPILOT_PROVIDER_TYPE: "openai", COPILOT_PROVIDER_BASE_URL: "http://100.102.141.104:8762/v1",
  COPILOT_MODEL: "glimmer", SSL_CERT_FILE: "/etc/ssl/certs/ca-certificates.crt" };
const r = await run({ command: "/srv/mbench/opt/copilot/copilot --version", environment: env, workingDirectory: `${T}/task`, timeoutMs: 60000,
  filesystem: { readwritePaths: [T], readonlyPaths: ["/usr", "/etc/ssl", "/etc/ca-certificates", "/srv/mbench/opt/copilot"],
                deniedPaths: ["/srv/mbench/home", "/home", "/root", "/srv/models", "/srv/cache"] },
  network: { egress: { default: "deny", allow: [{ to: [{ cidr: "100.102.141.104/32" }], ports: [{ protocol: "tcp", port: 8762 }] }] }, ingress: { default: "deny", hostLoopback: "deny" } } });
console.log(JSON.stringify({ exitCode: r.exitCode, stdout: r.stdout.slice(0, 400), stderr: (r.stderr || "").slice(0, 1200), cacheTop: fs.readdirSync(`${T}/cache`).concat(fs.readdirSync(`${T}/cli`)) }, null, 1));
