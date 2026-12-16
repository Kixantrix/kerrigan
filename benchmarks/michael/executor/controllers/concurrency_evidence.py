"""Build benchmarks/michael/curriculum/MBR5-concurrency-sweep.json from released, finalized sweep roots."""
import glob, hashlib, json, statistics, sys
from pathlib import Path
from benchmarks.michael.matrix import generate as g

S = Path("/Users/mvh/.copilot/session-state/a45ee9a4-394e-4af7-afba-d8f78ae19672/files/local-mxc")
SERVERS = {
    "ai02-halogen-fn-1m": {"label": "Qwen3.8-Flash-Next, Halogen 0.21.0, 1M configuration (YaRN x4; 1,048,576-position "
                                    "pool shared by 8 slots; drafting on up to 8 requests; greedy default)",
                           "pool": 1048576, "model": "halogen-qwen3.8-flash-next"},
    "ai01-halogen-ink": {"label": "Inkling-2-mini, Halogen 0.20.7-inkling PREVIEW (1,048,576-position pool shared by 8 "
                                  "slots; drafting OFF whenever >1 request generates; sampled T=1.0 default)",
                         "pool": 1048576, "model": "inkling-2-mini"},
    "ai01-halogen-fn-4x256k": {"label": "Qwen3.8-Flash-Next, Halogen 0.21.0, user's DEFAULT config on ai-01 (262,144 per "
                                         "request, one 1,048,576-position pool over 4 slots, no YaRN; drafting on; greedy "
                                         "default; lookup-table page cache ~19 GiB)",
                               "pool": 1048576, "slotContext": 262144, "levels": (1, 2, 4),
                               "model": "halogen-qwen3.8-flash-next"},
    "ai01-luce-fn-4slot": {"label": "Qwen3.8-Flash-Next, Lucebox UD-Q4_K_XL GGUF + MTP, 4-slot variant on ai-01 "
                                     "(--max-concurrency 4; 4 x 131,072 KV, 131,072 per request; T=0 sent explicitly; "
                                     "MTP draft depth k=7 with 1 live request, k=3 in the batched path; runtime "
                                     "comparison vs Halogen)",
                           "pool": 524288, "slotContext": 131072, "levels": (1, 2, 4),
                           "model": "qwen3.8-flash-next-luce"},
    "ai02-fn-v021": {"label": "Qwen3.8-Flash-Next, Halogen 0.21.0 default config 4 x 256K on ai-02 (SSD prompt cache on; "
                              "baseline before the 0.23.2 upgrade)",
                     "pool": 1048576, "slotContext": 262144, "levels": (1, 2, 4), "model": "halogen-qwen3.8-flash-next"},
    "ai02-fn-v0232": {"label": "Qwen3.8-Flash-Next, Halogen 0.23.2 default config 4 x 256K on ai-02 (same env, only the "
                               "image changed; SSD prompt cache engine-keyed, so cold at start)",
                      "pool": 1048576, "slotContext": 262144, "levels": (1, 2, 4), "model": "halogen-qwen3.8-flash-next"},
    "sf1214-256k": {"label": "DeepSeek-V4.1-Flash-1214, StrixFold TP2 over ai-01 + ai-02 (ONE USB4 cable; CONTEXT 262,144 "
                             "shared by STREAMS=4; DSpark drafts; nixlab EXL3 2.91bpw @31507125, local lock)",
                    "pool": 262144, "slotContext": 262144, "levels": (1, 2, 4), "model": "dsv41"},
    "ai01-qwen4-h0232": {"label": "Qwen4-35B-A3B, Halogen 0.23.2 on ai-01 (16 slots over one 1,048,576-position pool, "
                                  "262,144 per request; drafter-v2 drafting up to 64 requests; Qwen sampling T 0.6 + server "
                                  "think presence penalty 1.5)",
                         "pool": 1048576, "slotContext": 262144, "levels": (1, 2, 4, 8, 16), "model": "halogen-qwen4-35b-a3b"},
    "ai01-hfn-ssd": {"label": "Qwen3.8-Flash-Next, Halogen 0.21.0 default config 4 x 256K with the SSD prompt cache ON "
                               "(HALOGEN_CACHE_DIR on nvme0n1, 200 GiB budget; otherwise identical to the default-config rows)",
                     "pool": 1048576, "slotContext": 262144, "levels": (1, 4),
                     "model": "halogen-qwen3.8-flash-next"}}
h = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
med = lambda v: round(statistics.median(v), 1) if v else None
out = {"kind": "concurrency-sweep", "schema_version": 1,
       "taskSubset": json.loads(Path(__file__).with_name("local_tasks_sweep8.json").read_text()),
       "method": ("Frozen 8-task subset; N streams each run one agent session at a time from a shared queue on one "
                  "server, at concurrency levels 1, 2, 4 and 8; outcomes graded independently on the Mac after release. "
                  "Per-agent context ceiling = shared pool / N (each live request reserves prompt + max_tokens). Memory "
                  "headroom = minimum MemAvailable over the level (1 Hz ssh sampler). Prefill/decode tok/s and TTFT are "
                  "per-request medians from server timings where reported (n/a otherwise, never zero). Aggregate output "
                  "tok/s = total completion tokens / level wall time. Energy = GPU package power over the level wall."),
       "servers": {}}
for key, meta in SERVERS.items():
    levels = []
    for n in meta.get("levels", (1, 2, 4, 8)):
        R = S / f"mbr5-sweep-{key}-n{n}"
        fin, le, rel = (json.loads((R / f).read_bytes()) for f in ("finalized.json", "level-energy.json", "release.json"))
        # Coordinator task adjudications (MBR3-*-task-adjudication.json, evidence_root = this level root) turn a graded
        # fail into a disclosed task fault (unscored), as in the matrix.
        adjudicated = {}
        for cand in sorted(Path("benchmarks/michael/curriculum").glob("MBR3-*-task-adjudication.json")):
            rc = json.loads(cand.read_bytes())
            if rc.get("evidence_root") == R.name and rc.get("cause") == "task":
                run = R / "trials" / rc["task"] / f"repeat-{rc['repeat']}" / rc["model"]
                if rc.get("outcomeSha256") != h(run / "outcome.json") or rc.get("graderReportSha256") != h(run / "independent-grader/report.json"):
                    raise SystemExit(f"task adjudication mismatch {cand.name}")
                adjudicated[rc["task"]] = f"task fault ({rc.get('label')}; {cand.name})"
        status = [("task-caused" if o["task"] in adjudicated and o["status"] == "fail" else o["status"]) for o in fin["outcomes"]]
        reasons = [{"task": t, "stop": r} for t, r in adjudicated.items()]
        for o in fin["outcomes"]:
            if o["status"] not in ("pass", "fail"):
                stop = json.loads(Path(glob.glob(str(R / f"trials/{o['task']}/repeat-1/*/receipt/terminal.json"))[0]).read_bytes()).get("stopReason")
                reasons.append({"task": o["task"], "stop": "per-request deadline (600 s) under contention"
                                if "timeout" in str(stop) else "agent action budget" if "action_budget" in str(stop) else "broker denied an agent-requested action outside the task bounds (runtime stop; MB-010r precedent)" if "action_denied" in str(stop) else stop})
        pre, dec, ttft, outtok, prompt, cached, cache_ok = [], [], [], 0, 0, 0, True
        req_s, prefill_s, decode_s, split_ok = 0.0, 0.0, 0.0, True
        for t in glob.glob(str(R / "trials/*/repeat-1/*/receipt/terminal.json")):
            native = json.loads(Path(t).read_bytes())
            m = g.request_metrics(native, True)
            pre += m["input_tps"]; dec += m["output_tps"]; ttft += m["ttft_s"]
            finished = [e for e in native["localInference"]["events"] if e["type"] == "local_request_finished"]
            outtok += sum((e.get("usage") or {}).get("outputTokens") or 0 for e in finished)
            for e in finished:
                req_s += (e.get("wallMs") or 0) / 1000
                rt = e.get("responseTimings") or {}
                if isinstance(rt.get("prompt_ms"), (int, float)) and isinstance(rt.get("predicted_ms"), (int, float)):
                    prefill_s += rt["prompt_ms"] / 1000
                    decode_s += rt["predicted_ms"] / 1000
                else:
                    split_ok = False
            if m["prompt_tokens"] is None:
                cache_ok = False
            else:
                prompt += m["prompt_tokens"]; cached += m["cached_tokens"]
        levels.append({"streams": n, "root": R.name, "pass": status.count("pass"), "fail": status.count("fail"),
                       "unscored": len(status) - status.count("pass") - status.count("fail"), "unscoredReasons": reasons,
                       "perAgentContextCeiling": min(meta.get("slotContext", meta["pool"]), meta["pool"] // n), "minMemAvailableBytes": le.get("minMemAvailableBytes"),
                       "wallSeconds": round(le["wallSeconds"], 1),
                       "aggregateOutputTokPerSec": round(outtok / le["wallSeconds"], 1),
                       "medianPrefillTokPerSec": med(pre), "medianDecodeTokPerSec": med(dec), "medianTtftSeconds": med(ttft),
                       "cachedPercent": round(100 * cached / prompt, 1) if cache_ok and prompt else None,
                       "meanInFlightRequests": round(req_s / le["wallSeconds"], 2),
                       "meanDecodingStreams": round(decode_s / le["wallSeconds"], 2) if split_ok else None,
                       "pctStreamTime": ({"prefill": round(100 * prefill_s / (n * le["wallSeconds"]), 1),
                                          "decode": round(100 * decode_s / (n * le["wallSeconds"]), 1),
                                          "otherInRequest": round(100 * (req_s - prefill_s - decode_s) / (n * le["wallSeconds"]), 1),
                                          "toolOrIdle": round(100 * (1 - req_s / (n * le["wallSeconds"])), 1)} if split_ok else
                                         {"inRequest": round(100 * req_s / (n * le["wallSeconds"]), 1),
                                          "toolOrIdle": round(100 * (1 - req_s / (n * le["wallSeconds"])), 1)}),
                       "energyJoules": round(le["energyJoules"]), "released": rel["released"],
                       "finalizedSha256": h(R / "finalized.json"), "releaseSha256": h(R / "release.json"),
                       "levelEnergySha256": h(R / "level-energy.json")})
    out["servers"][key] = {**meta, "levels": levels}
Path(sys.argv[1]).write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
for key, v in out["servers"].items():
    for l in v["levels"]:
        print(key, l["streams"], f"{l['pass']}/{l['pass']+l['fail']}+{l['unscored']}u", l["aggregateOutputTokPerSec"],
              l["medianPrefillTokPerSec"], l["medianDecodeTokPerSec"], l["medianTtftSeconds"], l["cachedPercent"],
              round(l["minMemAvailableBytes"] / 2**30, 1) if l["minMemAvailableBytes"] else None, l["wallSeconds"])
