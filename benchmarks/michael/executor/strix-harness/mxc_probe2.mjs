// v31 probe 2: denied-path content, and each egress layer proven independently (MXC rules vs host nft skuid).
import { run } from "/srv/mbench/opt/sdk/node_modules/@microsoft/mxc-sdk/dist/v1/index.js";
import fs from "node:fs";
const W = "/srv/mbench/probe/work2"; fs.rmSync(W, { recursive: true, force: true }); fs.mkdirSync(W, { recursive: true });
const fsPolicy = { readwritePaths: [W], readonlyPaths: ["/usr", "/etc/ssl", "/etc/ca-certificates"],
                   deniedPaths: ["/srv/mbench/home", "/home", "/root", "/srv/models", "/srv/cache"] };
const net = (cidr, port) => ({ egress: { default: "deny", allow: [{ to: [{ cidr }], ports: [{ protocol: "tcp", port }] }] }, ingress: { default: "deny", hostLoopback: "deny" } });
const sh = (lines) => { fs.writeFileSync(`${W}/c.sh`, lines.join("\n") + "\n"); return `bash ${W}/c.sh`; };
const out = {};
let r = await run({ filesystem: fsPolicy, network: net("100.102.141.104/32", 8762), timeoutMs: 60000, command: sh([
  'echo "models-entries $(ls -A /srv/models 2>/dev/null | wc -l)"',
  'cat /srv/models/flashnext-exl3.DELETED.txt >/dev/null 2>&1 && echo "models-file ALLOWED" || echo "models-file blocked"',
  'cat /srv/cache/mb-ai02-backstop.sh >/dev/null 2>&1 && echo "cache-file ALLOWED" || echo "cache-file blocked"',
  'echo "mbench-home-entries $(ls -A /srv/mbench/home 2>/dev/null | wc -l)"',
  'echo "probe-root-entries $(ls -A /srv/mbench/probe 2>/dev/null | tr "\\n" " ")"'])});
out.denied = r.stdout;
// Layer 1 (MXC): MXC allows only :8762; nft temporarily also allows :8731 -> a block at :8731 is MXC's own rule.
r = await run({ filesystem: fsPolicy, network: net("100.102.141.104/32", 8762), timeoutMs: 60000,
  command: sh(['curl -s -m 5 -o /dev/null http://100.102.141.104:8731/health && echo "mxc-layer 8731 ALLOWED" || echo "mxc-layer 8731 blocked"'])});
out.mxcLayer = r.stdout;
// Layer 2 (nft via slirp skuid): MXC allows ai-01 :8731; nft does not -> a block is the host nft rule.
r = await run({ filesystem: fsPolicy, network: net("100.78.2.50/32", 8731), timeoutMs: 60000,
  command: sh(['curl -s -m 5 -o /dev/null http://100.78.2.50:8731/health && echo "nft-layer ai01 ALLOWED" || echo "nft-layer ai01 blocked"'])});
out.nftLayer = r.stdout;
console.log(JSON.stringify(out, null, 1));
