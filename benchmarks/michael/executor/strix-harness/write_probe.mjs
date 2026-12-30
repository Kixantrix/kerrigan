// v31: which unlisted paths are writable inside MXC Bubblewrap, and with what errno; does a deny mask on the run dir help?
import { run } from "/srv/mbench/opt/sdk/node_modules/@microsoft/mxc-sdk/dist/v1/index.js";
import fs from "node:fs";
const RUN = "/srv/mbench/probe/wrun"; fs.rmSync(RUN, { recursive: true, force: true });
fs.mkdirSync(RUN + "/task/.scratch/nested", { recursive: true }); fs.mkdirSync(RUN + "/trusted", { recursive: true });
const py = `import os
for p in ["${RUN}/outside", "${RUN}/task/../outside2", "/tmp/x", "/x", "/srv/x", "/etc/x", "/srv/mbench/x", "${RUN}/task/.scratch/ok", "${RUN}/task/ok"]:
    try:
        open(p, "w").write("x"); print(p, "WRITABLE")
    except OSError as e:
        print(p, type(e).__name__, e.errno)
`;
fs.writeFileSync(RUN + "/task/p.py", py);
const base = { command: `/usr/bin/python3 ${RUN}/task/p.py`, timeoutMs: 30000, network: { egress: { default: "deny" } } };
const variants = {
  asTranslated: { filesystem: { readwritePaths: [RUN + "/task"], readonlyPaths: ["/usr", RUN + "/trusted"] } },
  denyRunDir: { filesystem: { readwritePaths: [RUN + "/task"], readonlyPaths: ["/usr", RUN + "/trusted"], deniedPaths: [RUN] } },
  roRunDir: { filesystem: { readwritePaths: [RUN + "/task"], readonlyPaths: ["/usr", RUN, RUN + "/trusted"] } },
};
for (const [k, v] of Object.entries(variants)) {
  try { const r = await run({ ...base, ...v }); console.log("==", k, "exit", r.exitCode, "\n" + r.stdout + (r.stderr || "").slice(0, 300)); }
  catch (e) { console.log("==", k, "ERROR", String(e.message).slice(0, 200)); }
}
