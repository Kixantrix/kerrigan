// Bare MXC sandbox startup: 10 x /usr/bin/true with a task-like policy (no network), wall ms each.
const LINUX = process.platform === "linux";
const sdk = LINUX ? "/srv/mbench/opt/sdk/node_modules/@microsoft/mxc-sdk/dist/v1/index.js" : process.argv[2];
const { run } = await import(sdk);
const req = LINUX ? { containment: { type: "bubblewrap" }, filesystem: { readonlyPaths: ["/usr", "/srv/mbench/opt/bin/mbwrap"] }, network: { egress: { default: "deny" } },
                      command: process.argv[2] === "wrap" ? "/srv/mbench/opt/bin/mbwrap --nofork -- /usr/bin/true" : "/usr/bin/true" }
                  : { containment: { type: "seatbelt", config: { profileOverride: "(version 1)\n(deny default)\n(allow process-exec)\n(allow file-read*)\n(allow sysctl-read)\n(allow mach-lookup)\n", nestedPty: false, keychainAccess: false } }, command: "/usr/bin/true" };
const ms = [];
for (let i = 0; i < 10; i++) { const t = performance.now(); const r = await run({ ...req, timeoutMs: 30000 }); ms.push(performance.now() - t); if (r.exitCode !== 0) console.log("exit", r.exitCode, r.stderr); }
ms.sort((a, b) => a - b); console.log(process.platform, process.argv[2] || "", "median ms", Math.round(ms[5]), "min", Math.round(ms[0]), "max", Math.round(ms[9]));
