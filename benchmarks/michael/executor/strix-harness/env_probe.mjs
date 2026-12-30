import { run } from "/srv/mbench/opt/sdk/node_modules/@microsoft/mxc-sdk/dist/v1/index.js";
import fs from "node:fs";
const W = "/srv/mbench/probe/envw"; fs.mkdirSync(W + "/tmp", { recursive: true });
const base = { command: "/bin/echo ok", timeoutMs: 30000, filesystem: { readwritePaths: [W], readonlyPaths: ["/usr"] }, network: { egress: { default: "deny" } } };
const cases = {
  none: {}, pathUsrBin: { environment: { PATH: "/usr/bin:/bin" } },
  pathOpt: { environment: { PATH: "/srv/mbench/opt/bin:/usr/bin:/bin" } },
  tmpOk: { environment: { PATH: "/srv/mbench/opt/bin:/usr/bin:/bin", TMPDIR: W + "/tmp" } },
  tmpMissing: { environment: { PATH: "/srv/mbench/opt/bin:/usr/bin:/bin", TMPDIR: W + "/nope" } },
};
for (const [k, extra] of Object.entries(cases)) {
  try { const r = await run({ ...base, ...extra }); console.log(k, "exit", r.exitCode, JSON.stringify(r.stdout)); }
  catch (e) { console.log(k, "ERROR", String(e.message).slice(0, 160)); }
}
