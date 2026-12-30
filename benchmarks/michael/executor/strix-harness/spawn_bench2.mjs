import { run } from "/srv/mbench/opt/sdk/node_modules/@microsoft/mxc-sdk/dist/v1/index.js";
import fs from "node:fs";
const D = "/srv/mbench/probe/many"; fs.mkdirSync(D, { recursive: true });
const files = Array.from({ length: 60 }, (_, i) => { const f = `${D}/f${i}.txt`; fs.writeFileSync(f, "x"); return f; });
const PY = "/srv/mbench/opt/python/cpython-3.9.6-linux-x86_64-gnu/bin/python3.9";
async function bench(label, req) {
  const ms = []; for (let i = 0; i < 8; i++) { const t = performance.now(); const r = await run({ ...req, timeoutMs: 30000, network: { egress: { default: "deny" } } }); ms.push(performance.now() - t); if (r.exitCode) console.log(label, "exit", r.exitCode, (r.stderr||"").slice(0,200)); }
  ms.sort((a, b) => a - b); console.log(label.padEnd(34), "median ms", Math.round(ms[4]));
}
const base = ["/usr", "/srv/mbench/opt/bin/mbwrap", "/srv/mbench/opt/python/cpython-3.9.6-linux-x86_64-gnu"];
await bench("true, 3 ro mounts", { command: "/usr/bin/true", filesystem: { readonlyPaths: base } });
await bench("true, 63 ro mounts", { command: "/usr/bin/true", filesystem: { readonlyPaths: [...base, ...files] } });
await bench("python3.9 -c pass", { command: `${PY} -c pass`, filesystem: { readonlyPaths: base } });
await bench("python3.9 -I -S -c pass", { command: `${PY} -I -S -c pass`, filesystem: { readonlyPaths: base } });
await bench("mbwrap python3.9 -c pass", { command: `/srv/mbench/opt/bin/mbwrap --nofork -- ${PY} -c pass`, filesystem: { readonlyPaths: base } });
