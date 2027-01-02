# Plan: Michael Bench

Status: contracts, bounded engine proof, ledger/report, and three calibrated replay packages are integrated. MB-005 offline CLI and full-trial sandbox controls are next; actual cloud-session identity/isolation and scored model trials remain gated.

## Prior decisions

- Target the broader working day, starting with coding replays.
- Compare controlled model capability separately from practical native-agent systems.
- Preserve original Local AI Setup evidence and additive corrections; do not restart or take over its running research.
- Use trusted Kerrigan test-ladder, test-environment, scenario-test, and smoke-test skills.
- The initial planning increment authorized no model execution, downloads, spending, or production changes. The November 23 overnight handoff authorizes off-laptop implementation with synthetic fixtures, not additional laptop benchmarks.
- Include recurring hardware-aware discovery of models, runtimes, quantizations, caching/speculation options, and agent compatibility; propose evaluations before changing the working setup.
- Evaluate Kerrigan's own instruction/skill/tool/orchestration overhead and configuration effectiveness; preserve comparison portability to a future custom harness without selecting migration now.
- November 24: proceed with offline implementation, then evaluate first bench versions in cloud Copilot sessions explicitly pinned to MAI Code 2 (`mai-code-2`) and Claude Sonnet 5.5 (`claude-sonnet-5.5`). Cloud-hosted agent execution is not proof of a directly controlled model API. Retain requested versus observed model identity and unsupported controls.
- Actual time to verified completion is a primary comparison output, not only completion before a deadline. Separate queue/provisioning/setup, agent work, verification, and end-to-end elapsed time.
- December 1 (user direction): the bench answers "can this model do the hard work I already do", not "which model is best on contrived difficulty". New tasks come only from real work; don't build artificially harder evals or duplicate public benchmarks. Saturated tasks stay in the suite. Among models that clear the fit bar, choose on time, cost/energy and context/concurrency.
- December 2 (user direction): Qwen3.8-Flash-Next on Halogen is the current home default. Target config: up to 4 concurrent agents × 256K native context each (1M KV pool, no YaRN), with SSD prompt cache to follow.
- December 7 (user direction): always stop any other local model server (and bench VMs on the Mac) before running a local model window. Windows must refuse to start if another model server is resident. Earlier Qwen4 Mac rows ran with native Inkling co-resident (20 GB) and are superseded.
- December 13 (user: "MTPLX sounds pretty good. Let's go with that"): the Mac's standing model is Qwen4-35B-A3B on MTPLX 3.0.0, the exact configuration scored in ea6a186 (21/26, 81%; about 2x llama.cpp Q3_K_XL's speed at 84%, with 4-5 GB more memory). It replaces llama.cpp UD-Q3_K_XL. See "Mac standing model runbook" below.
- December 16 (user: "sometimes we should drive for some faster more targeted answers to how we can make the configuration better. That means not always isolating every variable and keeping attentive to outcomes"): use two modes.
  - **Tune** (the default for configuration questions): use the fastest test that can answer the question (microbench, iperf, 8-task subset, a single probe). Changing several knobs at once is fine when the goal is a better outcome. Stop early once the answer is clear, and report in a few lines.
  - **Confirm**: run the full 26 with controls and disclosures only for a configuration worth publishing as a scored row, or when the user asks.
  - Tune results are disclosed as exploratory and never pooled with scored rows.
- December 16: native epoch v30 omits `inference.allowMultipleToolCalls`, so stock Copilot CLI parallel tool calls apply. Epochs up to v29 pinned it `false`: every earlier cloud and BYOK row is labeled "parallel tools off (v≤29)" and is not rescored.
- December 16 (user: "very capable model to fit in the devices but qwen3.8 flash next seems a better fit for now"): StrixFold DeepSeek-V4.1-Flash-1214 is closed out. The final N=2/N=4 Copilot CLI tune (2026-12-17 06:59–10:33Z) was an environment abort, unscored and unmeasured: the executor Mac was on battery and in idle sleep for the whole window (pmset log), so sessions stalled to their timeouts and probes failed. It was not a StrixFold or concurrency fault. Qwen3.8-Flash-Next on Halogen stays the home default. StrixFold is wound down: its assets (image, inputs, pack, lock, confs) stay on disk, and there is no standing service.
- December 18 (user: park Nano, "not worth it yet"): Mistral 5 Nano (NemoChonk-Nano-95B-A7B, ggml-org MXFP4 GGUF) on llama.cpp b8cf501 on ai-02, exploratory only: 4 x 256K fits in 66 GiB, smoke OK, 240K depth 8/8, but the BF16-trunk HIP build decodes at 15 tok/s (24 on code) and prefills at 192 tok/s at depth. Best short-prompt result was Vulkan with a Q4_0 trunk requant and no MTP (43 tok/s decode, 625 tok/s 8K prefill), unvalidated for quality. No CLI tune or full 26 was run (MBR6-nano-exploratory.json). Watch: recheck when Halogen, Lucebox or ds4 ship Nano support, or a Q8/INT4-trunk recipe runs on gfx1151. Flash-Next on Halogen stays the standing default on both boxes.
- December 21 (standing user rule): every test enables the model's shipped draft/MTP head by default (native MTP, DSpark, DFlash or the runtime's equivalent). It is turned off only for a stated, disclosed reason: measured slower on that configuration, a quality or correctness regression, or a runtime that cannot run it. Earlier rows that ran without a shipped head keep their recorded condition and are not rescored.
- December 21 (user: "For AI PC I only want one model running at a time. Squeezing in multiple does nothing"): each Strix box (ai-01, ai-02) serves exactly one model. Don't propose or test co-resident models there, such as a second LLM or a drafter-sized sidecar beside Flash-Next. A model's own draft/MTP head is part of that one model.
- December 29 (user, after installing one Radeon AI PRO R9700 per Strix box): the one-model rule now applies per GPU, not per box. Test both ways of using a box before choosing: (A) two lanes, with the iGPU serving the big model and the R9700 serving a fast model or staying free for other work; (B) one model spread across the iGPU and the R9700. Testing is not started; wait for the user's go. R9700 fast-lane candidates are Muse Glimmer 1.5 and Flint 40B-A2.5B. Qwen3.8-27B is excluded (user: "too old"). User priorities (Dec 29): Muse Glimmer 1.5, Flash-Next (lanes and hybrid) and DeepSeek V4.1 Flash 1214 first. Flint only if independent evidence puts it on the quality/speed Pareto front; so far there are only vendor claims and small benches, with no AA index. Hy4.1 Flash only with a specific reason to expect it to beat these, and below DeepSeek. DeepSeek lead: the Lucebox cluster (2 x Strix 128 GB + R9700 each) reports up to 103 tok/s on code, but over a 100 GbE RDMA link (ConnectX); its fit over USB4/TCP is unverified. ai-01's R9700 is already used by the clanker decider (PyTorch). ai-02's R9700 is idle. Each R9700 negotiates PCIe Gen5 x16 per sysfs, but its DPM table shows Gen4 x4; bandwidth not measured.
- December 29 (user: "we should still upgrade that when we can"): pending platform upgrades for both Strix boxes. (1) Move to kernel 7.3 (the Ubuntu 26.10 stack in StrixFold's Framework guide) after the current R9700 campaign, so the engine comparisons aren't confounded mid-campaign. Each box gets a rollback boot entry, and Halogen, the R9700 engines and Clanker are re-verified afterwards. (2) Take the Framework Desktop BIOS with AMD's USB4 host-to-host setting as soon as Framework ships it (not released as of Dec 29; latest is 3.06). Both are done by the home-lab session once Michael Bench hands control back.
- December 30 (user: "we can keep qwen4 on here for now. we'll revisit glimmer on mac later"): the Mac stays on Qwen4-35B-A3B MTPLX. Muse Glimmer 1.5 on Splash (175 tok/s code; 8/8 at medium on the 8-task) is parked for a later Mac revisit. MTPLX does not support Glimmer, but it does support Mistral 5 Nano (Bare Speed pack for 48–63 GB Macs), an option for that revisit.
- December 30 (standing user rule: "for local models to test them at their full desired concurrency... Single thread tells us completion percent but little more"): run local-model task runs (8-task and full-26) at the configuration's intended concurrency, i.e. as many agents at once as the server is set up to serve (e.g. N=4 or N=8 on Glimmer R9700, N=4 on a 4-slot iGPU server). Report pass rate, wall time for the whole set, per-task median, aggregate decode and follow-up TTFT under load. Single-agent runs only when explicitly asked or for a comparison control. Earlier single-agent rows keep their recorded condition.
- December 30 (user: "Can we move the evals coding harness stuff to the strix boxes since they have a bunch of free cpu cores? May need to allocate a little RAM for that but as long as it doesn't get in way of GPU"): this supersedes the earlier "graders only on the Mac; Linux boxes inference-only" direction. The task driver, Copilot CLI agent sandboxes and Docker/podman grading move to the Strix boxes. Requirements: (1) run as a dedicated unprivileged user in a systemd slice with hard caps (start at 8 cores, 16 GiB, low IO weight) and no access to /dev/kfd, /dev/dri or /dev/accel; (2) agent and grader containers have no network except the model endpoint, and no access to tailnet services or host secrets; (3) prefer the box not under test, so harness CPU load doesn't skew timings, and disclose co-location when it can't be avoided; (4) the Strix iGPU's GTT is system RAM, so the harness RAM cap must leave the GPU model's allocation intact (watch ai-01's memory-pressure history); (5) it's a new harness-host condition (new epoch), validated by a parity control against an existing Mac-driven row before results are compared. This also removes the Mac AC/lid dependency.
- December 30 (user decision on AI judges): rubric and failure-attribution judges stay on the Mac, deferred and paced, with no GitHub/Copilot credentials on the Strix boxes. The Strix harness runs agent tasks and deterministic grading only; the Mac pulls run artifacts read-only for judging whenever it is next on.
- December 30 (user: "that's a gap in our framework"): the 26-task suite has no image-input tasks, so vision capability is untested, and all R9700/iGPU/Mac runs so far were text-only. Add vision tasks drawn only from the user's real work: screenshots to fix, photos or diagrams to turn into code or decisions, and checking rendered output. Each task needs deterministic checks where possible. Then rerun the candidate local models with vision on, recording each engine's vision cost (VRAM/RAM and context limits, e.g. Paiton --vision needs ~25 GiB free on the card + 15 GiB host RAM).
- December 30 (coordinator, after the v31 parity control): pass rates are comparable across harness hosts; per-task timings are compared only within the same harness host/epoch (v31 Strix tool calls are ~3x slower than on the M5, from single-thread CPU work). See `PARITY-v31.md`.
- December 30 (coordinator): image input via BYOK is the `v31-image-view` condition: a broker `view_image` op, gated on task.json `modality.agent_inputs: ["image"]` and the task's declared images, returning tool-result image content; the endpoint is declared vision-capable only when its server has vision on. Disclosed difference: stock Copilot CLI views images with its built-in view tool; ours uses the broker op.
- December 30 (coordinator): Mistral 5 Flash tune rule: if neither ds4 SSD streaming nor the llama.cpp resident iGPU+R9700 split reaches ~20 tok/s decode, skip the 8-task and park Flash with a note; otherwise run the 8-task at its intended concurrency.
- December 30 (user: "stop worrying about clanker for now. We can stop clanker entirely for now until we have a better setup for our models."): Clanker and clanker-decider are stopped on ai-01 until a better model setup exists. The ai-01 Clanker live-use gates are lifted, and ai-01 (iGPU + R9700) is available for bench and hybrid-engine experiments. The goal is to replace Qwen4 on ai-01 with a stronger model (candidate: Nano). Voice latency is not a constraint for now.
- December 31 (user chose "allow numerically-equivalent prompt processing on the R9700, tune it, then bench both builds"): for the Nano split engine (Crucible v0.63.0 + mb-split), the byte-identical rule is relaxed for prefill only. `split-exact` (decode experts on the R9700, output byte-identical to stock; ~106 tok/s N=1, ~215 N=4) stays the reference. `split-prefill` (gfx1201 WMMA prefill for mirrored layers; within ~2e-3 of an exact reference, like stock, but not bitwise equal) is a separate, disclosed condition, never pooled. It must pass equivalence checks (logit agreement, context-depth retrieval) and gets its own bench rows.
- December 31 (user: "I don't really care if igpu is completely loaded up... The r9700 is the part that needs to be loaded up because it can't be doing multiple things at once."): for the split engine, the goal is to maximise R9700 utilisation and tok/s. iGPU utilisation is not a target: spare iGPU compute and GTT are welcome, because the user will use them for other workloads. Report R9700 busy % (rocprof) as the headline utilisation metric. Use the iGPU (compute and GTT) wherever it adds speed or warm capacity (user: "don't purposefully avoid using it but don't fill it just because"); leftover iGPU capacity goes to decision models, TTS and STT. Report the iGPU footprint, so the remaining headroom is known.
- January 1 2027 (user: "E seems better to me in terms of processing faster and being more responsive, for example on a voice chat conversation those 0.2 would make each turn more responsive."): the Nano split engine's default is config E: 2 whole expert layers plus 120/512 experts per layer on the R9700, with the prefill weights on the R9700. E measures 165 / 285 / 353 tok/s at N=1/4/8, 0.30 s TTFT for a 640-token prompt, and 0.43 s for a warm 12K + 1.3K turn. D (148/512, prefill weights in GTT) stays a documented agent-throughput option: +3–6% decode, ~+0.2–0.25 s TTFT per turn.
- January 1 2027 (user: "Vision is a part of our setup"): deployed Nano configs, including the split engine, run with vision on. Runs meant to represent the deployed setup may not use `--no-vision`.
- January 1 2027 (user: "210w for -3% seems very reasonable"): the R9700 runs at a 210 W power cap for the deployed Nano split (E+vision). That's about −3% decode (161 / 279 / 345 tok/s at N=1/4/8) against 300 W, with ~50 W less on the R9700 and +13% tok/J. Prefill and TTFT are unchanged. The cap persists across reboots.
- January 1 2027 (user: "I definitely like having overflow nano on the igpu there so we could use it to recover another box if needed."): ai-01's iGPU runs Nano on stock Crucible (vision on, 4×262K) as standing overflow and failover capacity, with the same model id as ai-02's split. Qwen4 Halogen stays stopped. ai-01's R9700 remains reserved for training. Clanker gets a failover profile that points at ai-01.
- January 1 2027 (user: "Not sure what to do with the second box except I want the r9700 for training."): ai-01's R9700 is reserved for training. ai-01's iGPU and CPU stay available, e.g. as the worker/harness host, an overflow Nano (stock Crucible, iGPU), or Flash-Next. No choice made yet.
- December 23 (home-lab session, user-directed, 04:03Z): ai-01 Halogen :8731 now serves Qwen4-35B-A3B (`halogen-qwen4-35b-a3b`, Halogen 0.23.2, 6 slots x 65,536). Flash-Next is only on ai-02. Run any Flash-Next window against ai-02, and never restore Flash-Next on ai-01 after a window: ai-01's standing model is the home-lab session's call.

## Standing state (as of December 23)

| Host | Endpoint | Standing model | Runtime / config | Owner of the choice |
|---|---|---|---|---|
| ai-01 | 100.78.2.50:8731 | Qwen4-35B-A3B (`halogen-qwen4-35b-a3b`) | Halogen 0.23.2, 6 x 65,536 | home-lab session |
| ai-02 | 100.102.141.104:8731 | Qwen3.8-Flash-Next (`halogen-qwen3.8-flash-next`) | Halogen 0.23.2, 4 x 262,144, 1M pool, MTP drafter | user (Dec 2 / Dec 16 default) |
| Mac | 127.0.0.1:8090 | Qwen4-35B-A3B (`qwen4-35b-a3b`) | MTPLX 3.0.0, LaunchAgent `local.qwen4-mtplx` | user (Dec 13) |

A window restores whatever its host was serving at the start; it never swaps a host's standing model.

## Executor host preflight (standing, December 17)

Every window driven from the Mac must hold an idle-sleep assertion for its whole driver: run drivers as `caffeinate -i <driver>` (a process-scoped assertion; no power settings change). `byok_cohort.py` refuses to start (exit 4) unless a caffeinate holder's parent is in its own process chain. Before blaming a server for stalls (sessions hanging to timeout, transport probes failing), check `pmset -g log` for Sleep/DarkWake in the window; a sleeping executor is an environment abort, never a model or server result.

Also refused at start (exit 5, December 18): the lid closed (`ioreg` AppleClamshellState = Yes; clamshell sleep cannot be held off by an assertion) or battery power below 50% (`pmset -g batt`). During a run, a slot whose wall-clock time exceeds its monotonic time by more than 60 s (the host slept) is marked `host-sleep.json`, an environment abort, and the cohort stops instead of burning the remaining tasks.

## Home Strix box firmware runbook

- December 16 (user-approved): Framework Desktop BIOS 03.04 → 3.06 (LVFS 0.0.3.6, GUID eb68dbae-3aef-5077-92ae-9016d1f0c856, board FRANMFCP06) on ai-02, then ai-01. Applied remotely with `fwupdmgr update <System Firmware device id> --assume-yes --no-reboot-check` (UEFI capsule-on-disk, on AC), then a reboot. Each box was back in about 10 min with `fwupdmgr get-history` showing Success. Verified: `bios_version` 03.06, GTT 133143986176, cmdline unchanged (`amdgpu.gttsize=126976 ttm.pages_limit=32505856 iommu=pt`), thunderbolt0 at MTU 1500 with both 10.44.0.x/30 and 10.40.0.x/24, link 20 Gb/s per lane x2, Halogen autostarted.
- USB4 throughput (`strixfold/triage/*.json`): about 9.0 Gb/s per direction (10 + 10 bidirectional) before and after 3.06, at MTU 1500 and 65520, and at 1 or 4 streams. No core is pegged; the busiest softirq core is at ~31%. The IOMMU is already passthrough. The cap is AMD's host-to-host DMA path without the "USB4 H2H Enhancement" firmware setting. Framework has announced it, but 3.06 does not carry it. StrixFold measured +1–2% decode / +6% prefill from it, so the second cable matters more.
- Rollback: fwupd can downgrade with `fwupdmgr downgrade` (0.0.3.5 / 0.0.3.4 if LVFS still lists them). A failed capsule needs someone on site.

## Mac standing model runbook

LaunchAgent `local.qwen4-mtplx` (`~/Library/LaunchAgents/local.qwen4-mtplx.plist`, RunAtLoad + KeepAlive, log `~/Library/Logs/qwen4-mtplx.log`). It serves `http://127.0.0.1:8090/v1` with model id `qwen4-35b-a3b`, the same endpoint and id the llama.cpp server used, so client configs are unchanged.
- Runtime: `~/Library/Application Support/LocalModelEval/mtplx300-standing/runtime`, built with uv from MTPLX 3.0.0's own `uv.lock` (fastapi 0.136.1, pydantic 2.13.4; newer fastapi/pydantic make every chat request fail with a 500). Its `runtime-freeze.txt` matches the scored runtime.
- Pack: Youssofal/Qwen4-35B-A3B-MTPLX-Bare-Speed rev 9d7fca1a, under `LocalModelEval/qwen4-mtplx300-20261212/hf-cache` (Local AI setup's prep directory; do not delete it).
- Server: the argv/env of `mtplx serve --dry-run --json` (`launch-plan.json` next to the runtime), with `--model-id qwen4-35b-a3b`. Settings: ctx 262,144, 1 request, lossless, n-gram/PLE table streamed from SSD, SSD session cache in `mtplx300-standing/session-bank`, native MTP depth 3. Defaults are T 0.6, top_p 0.95, top_k 20 and presence 1.5 (Qwen-recommended); reasoning effort is the model default `high`.
- Health: `GET /health` (`ok`, `active_requests`); there is no llama.cpp `/slots`. Michael Bench Mac windows use client v27 with quiescence probe `health-active`.
- Verified on December 13 (`MBR5-mtplx300-standing-verify.json`): health and id; a short chat at 114 tok/s decode; SSD restore across `launchctl kickstart -k` (same continuation, 32 tokens re-prefilled, TTFT 21.5 s cold vs 2.2 s restored); relogin simulation (bootout + bootstrap) ready in 20 s; no other model server resident.

Rollback to llama.cpp Q3_K_XL (its plist and weights are kept):
1. `launchctl bootout gui/501/local.qwen4-mtplx && launchctl disable gui/501/local.qwen4-mtplx`
2. `launchctl enable gui/501/local.qwen4-llama && launchctl bootstrap gui/501 ~/Library/LaunchAgents/local.qwen4-llama.plist`
3. Check `curl -s 127.0.0.1:8090/slots` (llama.cpp) and `curl -s 127.0.0.1:8090/v1/models` (id `qwen4-35b-a3b`).

## First cloud pilot

Native preflight found documented CLI model/tool filtering, including `strict-tools-list: true`, but no executed proof of app-native answer isolation or external session cancellation. The parent's app schema supports cloud/model selection; child host-local schemas do not disprove those parent capabilities. Effective host kind and observed model identity were not attested by worktree paths or self-identification.

The user approved proving a supervised Copilot CLI runner inside a cloud session as the initial route, with future local models in mind. Treat this as a distinct practical-system harness condition, not app-native evidence. The trusted supervisor owns provider transport, cancellation, incremental evidence, and sandbox tool routing; evaluated agents get only checked answer-free exports through a broker. Keep task/result/verification contracts transport-neutral. Do not change existing local services or presume Copilot credentials/entitlements are portable to another model provider.

The user delegated the initial screening size and limits. Start with the three calibrated coding replays, one fresh session/attempt per task per model: six trials, sequential execution, a 60-minute active-trial safety cutoff, no automatic retries or cap continuations, and no human implementation assistance. Record intervention if a trial requires it. Stop the pilot on isolation, identity, or evidence-accounting failure; do not silently rerun. Use only existing authorized Copilot cloud-session access, with no new paid API, infrastructure, or model downloads.

Freeze exact task packages, harness/configuration receipts, timeout enforcement, model identities, verifier isolation, task order, and cost/credit observability before starting. Alternate model order across tasks to reduce systematic order bias. Record hidden or changing host/harness settings as limits on practical-system comparability, not matched controls. Provisioning and verifier failures remain in coverage.

This screen tests whether the bench captures meaningful task outcomes and timing differences. Three historical coding cases are not full working-day representation or evidence of statistical superiority. Inspect per-task traces and failure attribution, then add fresh multi-file implementation, planning, research, review, and disposable operations cases before a broader recommendation. Do not increase repetitions or expand the live matrix automatically.

Prerequisites: remaining MB-001 contracts, MB-002 isolation/engine proof, MB-003 calibrated packages, MB-004 ledger/report, and MB-005 offline smoke. Dispatch these as small dependency-ordered increments; do not launch scored model sessions with answers or verifier material available in their repository/history.

## Parallel foundation: Harness audit and configuration experiments

The initial read-only audit measured repository instruction sizes and inspected current profile/skill validators. It did not measure the actual runtime's composed context or performance. See [harness-evaluation.md](harness-evaluation.md) for evidence and limits.

Inventory advertised, preloaded, activated, and resource-loaded context separately. Add native phase/token measurements where supported, then compare baseline with bounded variants for task-specific skill loading, compact linked references, tool-catalog disclosure, and history/compaction. Keep mandatory policy, permissions, safety, and independent verification fixed.

Start with the coding slice and a small activation fixture set. Do not shorten profiles on faith or introduce a new custom runtime solely to reduce file sizes. Screen a few variants, freeze a promising configuration, and confirm it on held-out tasks before changing defaults.

Deliverable: attributable overhead/quality results and a versioned preferred configuration per tested cohort. Later, a custom harness adapter must consume the same tasks and preserve event/verifier contracts. GHCP controls that cannot be matched limit the comparison to practical-system evidence.

## Parallel foundation: Discovery and experiment planning

Define approved hardware capability profiles and a bounded source watchlist. Implement source provenance, candidate deduplication, fit triage, and evaluation-proposal generation alongside the offline bench foundation.

The inspected pilot receipt records an Apple M5 Max with 18 CPU cores, 40 GPU cores, 64 GiB unified memory, and macOS 27.2.1. Treat these as dated observations, not current free-memory or service-readiness proof. Self-hosted GPU leads remain unverified; see [discovery.md](discovery.md). Inventory verification is a prerequisite to target-specific fit claims.

Use Hugging Face metadata/cards and upstream GitHub releases/docs as primary discovery inputs; community measurements are leads with explicit provenance, not replacements for own measurements. Monitor runtime and agent compatibility as well as model releases. Prefer experiments with a plausible workflow benefit and low setup/evaluation burden over exhaustive sweeps.

Start with one research-only recurring job, not an automation group. Execution location and cadence require a separate decision: local scheduling needs the machine/app available; always-on cloud research needs an approved sanitized hardware profile and source-only access. Activation and model execution are separate permissions.

Deliverable: hardware-aware candidate changes and finite evaluation proposals. The source scout may operate before the full bench is ready, but must label its proposals as not yet executable when runner prerequisites are missing.

## Milestone 1: Evidence contract and offline engine fit

Completed first slice: MB-001a, commit `857004c`, provides a pure-standard-library import boundary that retains exact source bytes, SHA-256, opaque source payloads/conditions/attempts/denominators, unknown telemetry, and separate additive corrections. It was implemented and verified in the isolated cloud session; the reviewed four-file change is integrated on the Michael Bench branch. No real pilot data or local model services were accessed. This is not completion of the remaining task/target/condition contracts or engine proof.

MB-001b, commit `c2c73df`, adds validated versioned task/target/agent/condition/result descriptors and frozen cross-references, separate unknown/unsupported/not-applicable evidence, capability requirements, attempt/verifier/stop states, and source/clock-attributed completion timing. The historical importer remains unchanged; 109 focused contract tests pass. Descriptors are not runtime identity, budget enforcement, isolation, or persistence attestations. Actual private pilot ingestion remains outside these synthetic slices.

Inventory the actual pilot source and sanitized evidence schema. Preserve historic outcome labels and additive corrections; establish an importable contract using synthetic/redacted fixtures. Exercise one tiny fake-model task in the smallest candidate engine and prove hidden-verifier separation, native-event preservation, offline reproducibility, and report export.

Prefer Inspect for broader evaluation composition or Harbor for task/environment packaging only after the compatibility evidence. If neither preserves requirements with a small adapter, document the specific gap before proposing a custom runner. No speculative framework rewrite.

MB-002, commit `fe63f63`, demonstrated one Inspect AI 0.3.292 scripted mock task in a digest-pinned Docker sandbox, positive/negative independent verification after solver stop, event/timing export, failure fixtures, and killed-controller recovery. The full run retained 109 contract and six sandbox passes; the strengthened interruption test passed separately after its probe was corrected. No cases were skipped. This selects Inspect only for the bounded fixture: whole-trial deadlines, adversarial process quiescence, and native Copilot-session identity/isolation are not proven. Raw synthetic receipts remain on the execution host; committed verification.md records exact commands, digests, cleanup, and limitations. No model performance result exists yet.

Deliverable: reproducible offline runner slice and a documented engine decision. No inference required.

## Milestone 2: Three coding replays and honest reporting

Package the existing Kerrigan cases for foreign-reference milestone filtering (#405), implementation-status filtering (#409), and validator compatibility (#434). Each gets a requirement-only prompt, frozen base, hidden behavior/preservation checks, and fresh calibration receipts.

The #409 pilot is an offline adaptation of a historical live-GitHub requirement; label it accordingly. It is not live GitHub end-to-end evidence. Validator legacy compatibility is part of the task, not an evaluator defect to delete.

First report should explain correctness and incomplete attempts without model inference: synthetic success, regression, cap exhaustion, evaluator failure, cancellation, and missing telemetry cohorts. Import historic pilot results only as a separately labeled cohort.

MB-004 is integrated through `0e81c63`: a durable locked/hash-chained ledger and explicit compatible-cohort comparison API retain starts, retries, incomplete trials, partial assertions, and paired completion-time coverage. Review corrected nonadditive telemetry aggregation and nested configuration-payload compatibility; 142 focused checks pass. Usage sums require result-bound unit/quantity declarations; watts, rates, and unit prices are not summed. Synthetic reports are report-math evidence, not model results. The API does not execute trials, enforce deadlines, or establish native session identity/isolation.

MB-003, `cac8e3d`, adds exact-base allowlisted exports and separately hidden verification. Passed/total calibration counts are grouping: preservation 4/4, baseline regression 0/2, reference 6/6; status: 32/32, 0/8, 40/40; validator: 15/15, 7/10, 25/25. All had zero skips/errors. These calibrate behavioral grading, not model performance. Grouping covers pure logic, status is an offline adaptation, validator includes legacy-parser preservation; all three are publicly exposed historical cases. The trusted packager's repository contains answers and must never be the evaluated agent's accessible checkout.

Deliverable: a reproducible three-case coding suite and report contract.

## Milestone 3: Laptop-native practical baseline

The user selected direct local Copilot CLI with Microsoft eXecution Container
(MXC) for the first native pilot. This is local agent/tool execution with cloud
model inference, not the original cloud-hosted-tools condition. MB-006c proves
session-owned CLI setup/authentication, effective Seatbelt containment and tool
inventory, external termination and two bounded native canaries before scored
tasks. MXC is not a VM and does not OS-sandbox the CLI's in-process file tools;
those side channels must be mechanically excluded. Existing locked test skills
cover this route; no additional skill installation is needed.

MB-006c partial proof is integrated at `9790949`: official session-owned CLI
1.0.115 and MXC executor 1.1.0, actual synthetic Seatbelt denials, and successful
post-login access-only native session creation. Both selected models are
advertised enabled, but no invocation identity, model response or score exists.
Full effective native tool policy and escaped-descendant cutoff remain unproven;
the executor is continuing those gates. Direct-child reaping is explicitly
insufficient and does not permit canaries.

The MB-006c addendum at `b386fa8` records actual single external-tool inventory,
explicit SDK-session sandbox policy, fork/posix_spawn denials and live-handle
cancellation of a non-forking task. The handler is still a stub; those component
receipts do not prove integrated execution/recovery. Its implementation-turn
block is resolved by the explicit MB-006d continuation, using the same local
executor and unchanged two-canary allowance.

MB-006d's integrated native runner is retained through `5129a98`. Both original
canaries stopped on TLS trust-store initialization before candidate actions:
MAI active/cleanup 5.824s/0.105s, Sonnet 6.362s/0.088s. Native starts were at
least two/three due CLI-internal retries despite zero controller retries.
Requested model-call pins were observed, but backend invocation identity and
usage remain unknown. These are failed capability attempts, not model scores.
Their allowance is exhausted. MB-006e is a separate 20-turn **non-inference**
TLS diagnosis; it grants no replacement canary or scoring attempt.

MB-006e is integrated through `fd776dc`. The native HTTPS failure was isolated
to missing public-trust IPC in the custom trusted-CLI profile. With the pinned
public PEM and exactly three documented service grants, the installed native
transport returned a strictly validated HTTP 200. Parent review verified source,
archive and configuration bindings, the exact transport-only delta and unchanged
task profile. Live task credential/Keychain/trust-service/fork denials and owned
controller-loss/deadline cleanup are retained. No model prompt ran. Native
platform attestation and a separately authorized fresh canary condition remain
pending; neither original slot is restored, and model usage/identity remain
unknown. See `benchmarks/michael/local_transport/tls-diagnosis.json`.

The corrected-condition follow-up is [MB-006f](../../../.specify/briefings/MB-006f.md):
authorized local-agent attestation and two fresh, sequential 180+15-second
canaries, one per selected model. Preserve exhausted MB-006d slots separately;
this is readiness evidence, not a scored benchmark.

MB-006f is retained through `6fc4794`. Both sessions passed live HTTPS and
effective sandbox/tool checks and emitted matching native model-call starts,
but the 65,536-byte aggregate CLI stdout cap stopped them before tool execution.
MAI active/cleanup was 3.863s/0.055s; Sonnet 2.820s/0.048s. These are cutoff
durations, not completion times. Both new slots are spent, no retry event was
observed before cutoff, later events and full usage/backend identity remain
unknown. [MB-006g](../../../.specify/briefings/MB-006g.md) addresses protocol
versus candidate-output budgets with offline evidence only, zero new prompts.

MB-006g integrated at `5761e49` separates finite native protocol budgets from
unchanged candidate output/action budgets. Retained-stream replay and a labeled
synthetic owner/broker loop passed; fresh native HTTPS, task denials and owned
cutoff evidence are retained. No model prompt ran and old approvals stay stale.
[MB-006h](../../../.specify/briefings/MB-006h.md) proposes two fresh live tool-loop
checks under the new fixed limits, pending direct human authorization.

MB-006h was directly authorized and integrated at `9febde3`. Sonnet completed
the real native write/run/result/idle readiness loop with `5\n`, 4.357 active
seconds plus 0.041 cleanup, three natural calls and native token counters.
This is not independently graded historical work or comparative performance.
MAI stopped before actions on the separate native HTTP-response 65,536-byte
limit, 3.746 active plus 0.073 cleanup seconds. Six slots are now spent.
[MB-006i](../../../.specify/briefings/MB-006i.md) reviews the full budget chain
and source/environment binding offline, without new prompts.

MB-006i integrated at `460fa55` binds `proof.py` and explicit cross-layer budgets
and validates large synthetic observations/tool-result handoff. Its expanded
resource envelope is offline-proposed, not an authorized live condition;
native acceptance/counting of the changed HTTP limit remains unverified.
All six existing slots stay spent. Next,
[MB-006j](../../../.specify/briefings/MB-006j.md) implements independent grading
for the real validator replay offline, without waiting on another canary.

MB-006j integrated at `9c35f62` after correcting controller-loss containment.
The independent Docker observation grader preserves 15 preservation plus 10
regression assertions; base15/15+7/10 and reference25/25 reproduced twice.
Independent owner deadline/liveness covers running and create/start-gap
controller loss; owner/proof loss stays ungraded with cleanup unproven.
Parent verified all 141 evidence-member hashes and executed-policy bindings.
[MB-006k](../../../.specify/briefings/MB-006k.md) connects native task staging,
bounded candidate collection and this grader offline, zero inference, before
proposing an actual model-driven replay.

MB-006k integrated at `789cc3f`: real native task staging/write/run/collection
hands exact source to independent Docker grading only after owned quiescence.
Trusted base/reference fixtures retain 15/15+7/10 versus25/25, not model scores.
Parent verified all 94 archive-member hashes, 23 source bindings and 32 preserved
historical artifacts. The macOS task boundary and post-stop tamper rejection
have actual offline evidence; no new model prompt or slot was used.
[MB-006l](../../../.specify/briefings/MB-006l.md) prepares and freezes the real
model-driven condition, public self-test/repair workflow and result/ledger
handoff offline. Fresh direct human authorization remains necessary afterward.

After the bench reliably grades real tasks, measures independently verified
completion time and preserves lifecycle/cost evidence, coordinate with the
existing **Local AI setup** session to evaluate its models. Freeze the current
model/runtime/hardware inventory and run separate local-model conditions through
the same applicable task/verdict contracts. Canary success alone does not close
this gate. Keep the original ad hoc pilot read-only, historical and unpooled.

Run a bounded baseline with the actual agent/provider the user uses, after environment and execution-budget approval. Attribute calls from native counters/logs, verify tools and outcome independently, record actual context/cache/reasoning transport, and restore all owned temporary changes.

Then compare another explicitly chosen target under a frozen matched condition. Do not infer native-agent quality from the existing endpoint pilot. Use a small screening batch before funding repetitions; freeze repeats/order/deadline/intervention policy before execution.

Deliverable: a practical setup comparison with workload evidence, not just decode throughput.

## Milestone 4: Self-hosted and cloud portability

Separate inference host from agent and verifier hosts. Add one disposable self-hosted target and one approved cloud endpoint without assuming model weights or cloud energy are inspectable. Prove the same task/result contract and capability-based blocking.

Deliverable: comparable cohorts with explicit environment and telemetry differences.

## Milestone 5: Broader working-day curriculum

Add fresh cases for planning/briefings, evidence-backed research, review/repair, and disposable operations. Calibrate each rubric before a model comparison. Use held-out objective checks first; human judgment is limited to irreducible quality judgments with recorded rubric and time.

Begin family-specific recommendations for interactive, background, offline/private, and cost-constrained work. Select task weights from an approved representative work mix only if a weighted recommendation is later needed; retain unweighted per-family evidence.

## Dispatch and routing

Implementation tasks are listed in [tasks.md](tasks.md). Contracts, bounded engine proof, ledger/report, calibrated packages, and MB-005 offline CLI are integrated. Native cloud-session identity and tool-boundary isolation must still be demonstrated before scored execution. Create scoped briefings and run conflict prediction before parallel assignment.

MB-005 is integrated through `a41376d`: the synthetic CLI ties actual sandbox execution to independent trusted grading, ledger/report output, whole-trial deadlines, interrupted recovery, and bounded stdout/stderr capture. Review corrected false success from candidate sentinel/tampering and uncapped stream accumulation. The cloud execution receipt records 161 passing checks and two fresh-state smoke runs (14.75s and 14.50s), excluding preprovisioning; these are synthetic harness checks, not model performance. Both output-overflow cases stop before grading with ungraded outcomes and unknown completion times. The committed [grading](../../../benchmarks/michael/cli/evidence/grading-proof.json) and [stream](../../../benchmarks/michael/cli/evidence/stream-proof.json) receipts preserve raw proof and source snapshots; original vulnerable false-success evidence stays explicitly invalid.

MB-006b native canaries are blocked before inference: CLI 1.0.112 initialized ACP, but native session creation failed with `ENOTFOUND` resolving `api.enterprise.githubcopilot.com/meta`. This is observed endpoint-resolution failure, not established authentication failure or model unavailability. The [preflight receipt](../../../benchmarks/michael/native_transport/verification.md), integrated at `8ef44bf`, records zero model prompts/canaries and no implemented transport, tool-inventory, isolation, or cancellation proof. The resumed slice diagnoses public endpoint reachability without credentials or network/configuration workarounds and implements offline transport/broker/supervision checks independently. Only native canaries remain gated on restored authorized reachability and proven isolation; offline progress must not be reported as native proof. No scored model results exist.

The independent MB-006b broker/supervisor proof is integrated through `7c7e279`,
including fail-closed recovery after supervisor loss; its cloud receipt records
129 passing checks. This is real Docker/fake-client evidence, not native model
execution. Cloud canaries stay paused while MB-006c owns the shared two-canary
budget for the selected local route.

Offline contracts, fixtures, reporting, and fake-model smoke work: `R-cloud-default`, using sanitized repository-contained materials.

Laptop-native integration and telemetry: `R-local.os-specific` / `R-local.device-io`. Personal credentials, if required, additionally match `R-local.paid-secret`. Local attestation applies to hardware evidence.

Self-hosted/cloud adapters are cloud-safe when configured capabilities and approved credentials are available. Actual target access and spending must be authorized separately; never move private pilot material merely to make a task cloud-runnable.

Public-source discovery with approved sanitized profiles: `R-cloud-default`. Reading current local inventory or locally running services: `R-local.device-io`; OS telemetry also matches `R-local.os-specific`. Scheduling location is an availability decision, not a reason to bypass data eligibility.

## Standing autonomy (user direction, 2026-11-25)

User: "I don't want to be asked ANYTHING in the process. The bench should be
set it and you run through and learn what you need to about the models and tell
me afterwards how they stack up for my use case."

This is the standing authorization for frozen, reviewed Michael Bench
conditions. Executors do not ask the human. Before each live run the
coordinator reviews the exact frozen condition, and the executor records the
condition digest plus this direction as its authorization. Safety boundaries
still apply: credential state stays uninspected, there is no host execution of
generated code, and limits are finite and frozen per condition. Attempts,
retries and errors are preserved, and unknowns are never treated as zero. The
human receives a single comparative report afterwards.

User, follow-up: "That doesn't mean btw that if something fails you skip it. You
are expected to make the system work."

Harness, transport, provider-limit or environment failures do not end the
evaluation. The executor diagnoses each one, fixes it, re-freezes the condition
and reruns as a new, disclosed attempt. The failed attempt is preserved and is
never relabeled as a model outcome. A model's own failure on the task is a
result, so it is not "fixed" by rerunning; it is preserved.

User approval (2026-11-27, via ask_user): "Yes, keep it awake during any bench run."
Bench executors may run an unprivileged, process-scoped `caffeinate -i -w <driver-pid>`
for the life of any bench cohort or window driver, cloud or local, and release it
at completion. No pmset, settings, display, disk or privileged changes. Lid-close
and manual sleep still apply. Any slot that spans a sleep is still detected from
pmset logs and recorded as environment/unscored, with a disclosed rerun.
