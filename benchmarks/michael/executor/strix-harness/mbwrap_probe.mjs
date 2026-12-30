import { run } from "/srv/mbench/opt/sdk/node_modules/@microsoft/mxc-sdk/dist/v1/index.js";
import fs from "node:fs";
const RUN = "/srv/mbench/probe/wrun"; fs.rmSync(RUN, { recursive: true, force: true });
fs.mkdirSync(RUN + "/task/.scratch/nested", { recursive: true }); fs.mkdirSync(RUN + "/trusted", { recursive: true });
fs.writeFileSync(RUN + "/task/allowed.py", "");
const py = `import os, tempfile
os.environ["TMPDIR"] = "${RUN}/task/.scratch"; tempfile.tempdir = None
for p in ["${RUN}/outside", "/tmp/x", "/x", "/srv/mbench/x", "${RUN}/task/notgranted", "${RUN}/task/allowed.py", "${RUN}/task/.scratch/ok"]:
    try: open(p, "w").write("x"); print(p, "WRITABLE")
    except OSError as e: print(p, type(e).__name__, e.errno)
with tempfile.NamedTemporaryFile(delete=False) as f: f.write(b"t")
print("tempfile", f.name, open(f.name, "rb").read())
try: os.fork(); print("fork ALLOWED")
except OSError as e: print("fork", type(e).__name__, e.errno)
`;
fs.writeFileSync(RUN + "/task/p.py", py);
const js = `import fs from "node:fs"; import cp from "node:child_process";
try { fs.writeFileSync("${RUN}/outside-js", "x"); console.log("js outside WRITABLE"); } catch (e) { console.log("js outside", e.code); }
console.log("js spawn", cp.spawnSync("/usr/bin/true").error ? "blocked" : "ALLOWED");`;
fs.writeFileSync(RUN + "/task/p.mjs", js);
const W = "/srv/mbench/opt/bin/mbwrap --nofork --rw " + RUN + "/task/.scratch --rw " + RUN + "/task/allowed.py --";
const pol = { timeoutMs: 30000, network: { egress: { default: "deny" } },
  filesystem: { readwritePaths: [RUN + "/task/.scratch", RUN + "/task/allowed.py"], readonlyPaths: ["/usr", "/srv/mbench/opt/bin/mbwrap", "/srv/mbench/owned/node24", RUN + "/task", RUN + "/trusted"] } };
for (const cmd of [`${W} /usr/bin/python3 ${RUN}/task/p.py`, `${W} /srv/mbench/owned/node24/node-v24.11.1-linux-x64/bin/node ${RUN}/task/p.mjs`]) {
  const r = await run({ ...pol, command: cmd }); console.log("== exit", r.exitCode, "\n" + r.stdout + (r.stderr || "").slice(0, 400));
}
