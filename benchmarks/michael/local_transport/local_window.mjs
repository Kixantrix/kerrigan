import { spawn, spawnSync } from "node:child_process";
import { homedir } from "node:os";
import { performance } from "node:perf_hooks";
import { loadavg } from "node:os";
import { basename } from "node:path";
import { localLoop, validateLocalCondition, LOCAL_LIMITS, localFetch, PC_ACKNOWLEDGED, isRemote, isMacLocal,
    remoteHostAllowed } from "./local_inference.mjs";

// MTPLX /health carries growing diagnostic counters (~76 KB observed 2026-11-27); stay bounded.
export const LOCAL_METADATA_BYTES = 1048576;

export function metadataSnapshot() {
    const command = (file, args) => {
        const result = spawnSync(file, args, { timeout: 2000, maxBuffer: 262144, encoding: "utf8" });
        if (result.error || result.status !== 0) throw new Error("local_metadata_snapshot_failed");
        return result.stdout;
    };
    const heavyProcesses = command("/bin/ps", ["-A", "-c", "-o", "pcpu=,rss=,comm="])
        .trim().split("\n").map(line => line.trim().match(/^([\d.]+)\s+(\d+)\s+(.+)$/))
        .filter(Boolean).filter(parts => Number(parts[1]) >= 15 || Number(parts[2]) >= 1048576)
        .map(parts => ({ name: basename(parts[3]), cpuPercent: Number(parts[1]),
            residentBytes: Number(parts[2]) * 1024 }));
    const pressure = command("/usr/bin/memory_pressure", ["-Q"])
        .match(/System-wide memory free percentage:\s*(\d+)%/);
    if (!pressure) throw new Error("local_memory_pressure_unavailable");
    // This sysctl exposes dispatch flags, not XNU's internal pressure enum.
    const pressureFlag = command("/usr/sbin/sysctl", ["-n", "kern.memorystatus_vm_pressure_level"]).trim();
    const memoryPressureState = { "1": "normal", "2": "warning", "4": "critical" }[pressureFlag];
    if (!memoryPressureState) throw new Error("local_memory_pressure_unavailable");
    const swap = command("/usr/sbin/sysctl", ["-n", "vm.swapusage"])
        .match(/used\s*=\s*([\d.]+)([MG])/);
    if (!swap) throw new Error("local_swap_metadata_unavailable");
    return { loadAverage: loadavg(), memoryPressureFreePercent: Number(pressure[1]),
        memoryPressureState, swapUsedBytes: Number(swap[1]) * (swap[2] === "G" ? 1073741824 : 1048576),
        heavyProcesses, condition: memoryPressureState === "normal" ?
            "local-laptop; background isolation not established by pressure metadata" : "contended/non-isolated",
        modelPeakMemoryBytes: null, energyJoules: null };
}

// Remote home-lab metadata: read-only sysfs/procfs over ssh (key-based, BatchMode; the key file is never read
// by the bench). The amdgpu device is the first DRM card with PCI vendor 0x1002.
const REMOTE_PROBE = String.raw`grep -E '^(MemTotal|MemAvailable|SwapTotal|SwapFree):' /proc/meminfo; echo "loadavg $(cut -d' ' -f1-3 /proc/loadavg)"; for d in /sys/class/drm/card*/device; do [ -r "$d/vendor" ] && [ "$(cat "$d/vendor")" = 0x1002 ] || continue; for h in "$d"/hwmon/hwmon*; do for f in power1_average power1_input temp1_input; do [ -r "$h/$f" ] && echo "$f $(cat "$h/$f")"; done; done; for f in mem_info_gtt_used mem_info_gtt_total mem_info_vram_used mem_info_vram_total gpu_busy_percent; do [ -r "$d/$f" ] && echo "$f $(cat "$d/$f")"; done; break; done`;
const POWER_LOOP = String.raw`P=; for d in /sys/class/drm/card*/device; do [ -r "$d/vendor" ] && [ "$(cat "$d/vendor")" = 0x1002 ] || continue; for h in "$d"/hwmon/hwmon*; do for f in power1_average power1_input; do [ -r "$h/$f" ] && P="$h/$f" && break 3; done; done; done; [ -n "$P" ] || { echo NOPOWER; exit 0; }; echo "SOURCE $(basename "$P")"; while :; do echo "$(date +%s%N) $(cat "$P")"; sleep 1; done`;
// The owner runs with HOME set to its own run state, so the identity and known_hosts are absolute paths in the
// user's ~/.ssh, frozen in the condition (the key file is passed to ssh, never read by the bench). Host keys must
// already be known (StrictHostKeyChecking=yes); no user ssh_config is consulted.
export function sshIdentity(condition) {
    const identity = condition?.sshIdentity ?? `${homedir()}/.ssh/homelab_ed25519`;
    if (!/^\/Users\/[A-Za-z0-9._-]+\/\.ssh\/homelab_ed25519$/.test(identity)) throw new Error("remote_ssh_identity_denied");
    return identity;
}
function sshArgs(host, command, identity) {
    if (!remoteHostAllowed(host)) throw new Error("remote_host_denied");
    return ["-F", "/dev/null", "-i", identity, "-o", `UserKnownHostsFile=${identity.replace(/homelab_ed25519$/, "known_hosts")}`,
        "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", "-o", "StrictHostKeyChecking=yes", "-o", "IdentitiesOnly=yes",
        `ops@${host}`, command];
}
export function parseRemoteProbe(text) {
    const value = {};
    for (const line of text.split("\n")) {
        const kv = /^(\w+):?\s+(.+?)(?:\s+kB)?$/.exec(line.trim());
        if (!kv) continue;
        value[kv[1]] = kv[1] === "loadavg" ? kv[2].split(" ").map(Number) : Number(kv[2]);
    }
    const kib = key => Number.isFinite(value[key]) ? value[key] * 1024 : null;
    const total = kib("MemTotal"), available = kib("MemAvailable");
    if (!total || available === null || kib("SwapTotal") === null || kib("SwapFree") === null)
        throw new Error("remote_metadata_unavailable");
    return { host: "remote", memTotalBytes: total, memAvailableBytes: available,
        memAvailablePercent: available * 100 / total, swapUsedBytes: kib("SwapTotal") - kib("SwapFree"),
        loadAverage: value.loadavg ?? null,
        gpuPowerWatts: Number.isFinite(value.power1_average ?? value.power1_input) ?
            (value.power1_average ?? value.power1_input) / 1e6 : null,
        gpuPowerSource: Number.isFinite(value.power1_average) ? "amdgpu hwmon power1_average" :
            Number.isFinite(value.power1_input) ? "amdgpu hwmon power1_input" : null,
        gpuTempC: Number.isFinite(value.temp1_input) ? value.temp1_input / 1000 : null,
        gttUsedBytes: value.mem_info_gtt_used ?? null, gttTotalBytes: value.mem_info_gtt_total ?? null,
        gpuBusyPercent: value.gpu_busy_percent ?? null };
}
export function remoteSnapshot(host, identity = sshIdentity()) {
    const result = spawnSync("/usr/bin/ssh", sshArgs(host, REMOTE_PROBE, identity), { encoding: "utf8", timeout: 10000,
        maxBuffer: 65536 });
    if (result.status !== 0) throw new Error("remote_metadata_unavailable");
    return parseRemoteProbe(result.stdout);
}
// Trapezoidal energy over [startNs, endNs] from (ns, microwatt) samples; coverage is disclosed, never padded.
export function integrateEnergy(samples, startNs, endNs) {
    const inside = samples.filter(([t]) => t >= startNs && t <= endNs);
    if (inside.length < 2) return { energyJoules: null, samples: inside.length, coverage: 0 };
    let joules = 0;
    for (let i = 1; i < inside.length; i++)
        joules += (inside[i][1] + inside[i - 1][1]) / 2 / 1e6 * Number(inside[i][0] - inside[i - 1][0]) / 1e9;
    const span = Number(inside.at(-1)[0] - inside[0][0]);
    return { energyJoules: joules, samples: inside.length, coverage: span / Number(endNs - startNs),
        meanWatts: joules / (span / 1e9) };
}
// Persistent background sampler (one ssh stream per task owner, 1 Hz): power, busy, memory, swap. Boundaries read
// the latest sample and per-request energy integrates the stream on the CLIENT monotonic clock, so no ssh work
// sits on the request critical path. Unavailable power is UNKNOWN, never zero.
const SAMPLER_LOOP = String.raw`D=; for d in /sys/class/drm/card*/device; do [ -r "$d/vendor" ] && [ "$(cat "$d/vendor")" = 0x1002 ] && D=$d && break; done; P=; for h in "$D"/hwmon/hwmon*; do for f in power1_average power1_input; do [ -r "$h/$f" ] && P="$h/$f" && break 2; done; done; echo "SOURCE $(basename "$P" 2>/dev/null)"; while :; do m=$(awk '/^(MemTotal|MemAvailable|SwapTotal|SwapFree):/{printf "%s ",$2}' /proc/meminfo); echo "S $( [ -n "$P" ] && cat "$P" || echo -) $(cat "$D/gpu_busy_percent" 2>/dev/null || echo -) $m$(cat "$D"/hwmon/hwmon*/temp1_input 2>/dev/null | head -1 || echo -) $(cat "$D/mem_info_gtt_used" 2>/dev/null || echo -)"; sleep 1; done`;
export function parseSamplerLine(line, atMs) {
    const p = line.trim().split(/\s+/);
    if (p[0] !== "S" || p.length < 9) return null;
    const num = v => /^\d+$/.test(v) ? Number(v) : null;
    const [power, busy, memTotal, memAvail, swapTotal, swapFree, temp, gtt] = p.slice(1).map(num);
    if (!memTotal || memAvail === null || swapTotal === null || swapFree === null) return null;
    return { atMs, powerWatts: power === null ? null : power / 1e6, gpuBusyPercent: busy,
        memAvailablePercent: memAvail * 100 / memTotal, memTotalBytes: memTotal * 1024, memAvailableBytes: memAvail * 1024,
        swapUsedBytes: (swapTotal - swapFree) * 1024, gpuTempC: temp === null ? null : temp / 1000, gttUsedBytes: gtt };
}
// Energy over [t0, t1] (client ms): trapezoid over samples inside the interval, edges held at the nearest sample
// within 2 s. Coverage and sample count are disclosed.
export function streamEnergy(samples, t0, t1) {
    const powered = samples.filter(s => s.powerWatts !== null);
    const near = powered.filter(s => s.atMs >= t0 - 2000 && s.atMs <= t1 + 2000);
    if (!near.length || t1 <= t0) return { energyJoules: null, samples: 0, reason: "no-power-samples" };
    const inside = near.filter(s => s.atMs >= t0 && s.atMs <= t1);
    const at = t => {  // linear interpolation between neighbouring samples, clamped at the ends
        const after = near.find(s => s.atMs >= t), before = [...near].reverse().find(s => s.atMs <= t);
        if (!after || !before || after === before) return (after ?? before).powerWatts;
        return before.powerWatts + (after.powerWatts - before.powerWatts) * (t - before.atMs) / (after.atMs - before.atMs);
    };
    const points = [{ atMs: t0, w: at(t0) }, ...inside.map(s => ({ atMs: s.atMs, w: s.powerWatts })), { atMs: t1, w: at(t1) }];
    let joules = 0;
    for (let i = 1; i < points.length; i++) joules += (points[i].w + points[i - 1].w) / 2 * (points[i].atMs - points[i - 1].atMs) / 1000;
    return { energyJoules: joules, meanWatts: joules / ((t1 - t0) / 1000), samples: inside.length,
        coverage: Math.min(1, inside.length / Math.max(1, (t1 - t0) / 1000)) };
}
export function remoteSampler(host, identity, { spawnImpl = spawn, now = () => performance.now() } = {}) {
    const samples = [];
    let source = null, failed = null, buffer = "";
    const child = spawnImpl("/usr/bin/ssh", sshArgs(host, SAMPLER_LOOP, identity), { stdio: ["ignore", "pipe", "ignore"] });
    child.stdout.setEncoding("utf8");
    child.stdout.on("data", chunk => {
        buffer += chunk;
        const lines = buffer.split("\n");
        buffer = lines.pop();
        for (const line of lines) {
            if (line.startsWith("SOURCE")) { source = line.slice(7).trim() || null; continue; }
            const sample = parseSamplerLine(line, now());
            if (sample) { samples.push(sample); if (samples.length > 21600) samples.shift(); }
        }
    });
    child.on("exit", code => { failed = failed ?? `sampler_exit:${code}`; });
    const stopAll = () => { try { child.kill("SIGTERM"); } catch {} };
    process.once("exit", stopAll);
    return {
        latest(maxAgeMs = 5000) {
            const last = samples.at(-1);
            return last && now() - last.atMs <= maxAgeMs ? last : null;
        },
        meter: {
            start: () => ({ t0: now() }),
            async stop(state) {
                return { ...streamEnergy(samples, state.t0, now()), source: source ? "amdgpu hwmon " + source : null,
                    scope: "GPU package power, 1 Hz persistent stream, client clock, request span (off the critical path)" };
            } },
        stop: stopAll, failure: () => failed, samples };
}

// Per-request GPU power meter (1 Hz, remote clock). Unavailable power is UNKNOWN, never zero.
export function remoteMeter(host, identity = sshIdentity()) {
    return {
        start() {
            const child = spawn("/usr/bin/ssh", sshArgs(host, POWER_LOOP, identity), { stdio: ["ignore", "pipe", "ignore"] });
            const state = { child, text: "", first: null };
            child.stdout.setEncoding("utf8");
            child.stdout.on("data", chunk => { if (state.text.length < 1048576) state.text += chunk; });
            return state;
        },
        async stop(state) {
            await new Promise(resolve => setTimeout(resolve, 1100));  // one trailing sample
            state.child.kill("SIGTERM");
            const lines = state.text.split("\n").filter(Boolean);
            if (lines[0] === "NOPOWER" || !lines.length)
                return { energyJoules: null, source: null, reason: lines.length ? "power-unavailable" : "no-samples" };
            const source = lines[0].startsWith("SOURCE ") ? "amdgpu hwmon " + lines.shift().slice(7) : null;
            const samples = lines.map(line => line.split(" ")).filter(p => p.length === 2 && /^\d+$/.test(p[0]) &&
                /^\d+$/.test(p[1])).map(([t, w]) => [BigInt(t), Number(w)]);
            if (samples.length < 2) return { energyJoules: null, source, reason: "too-few-samples" };
            const result = integrateEnergy(samples, samples[0][0], samples.at(-1)[0]);
            return { ...result, source, scope: "GPU/APU package power on the remote box, 1 Hz, request span on the remote clock (start includes ssh setup lag)" };
        } };
}

export function localWindow({ condition, record, fetcher = undefined, clock = Date.now,
    snapshot = metadataSnapshot, remoteMetadata = undefined, meter = undefined }) {
    validateLocalCondition(condition);
    const remote = isRemote(condition);
    const remoteHost = remote ? (condition.remoteHost ?? new URL(condition.endpoint).hostname) : null;
    const macLocal = isMacLocal(condition);
    const identity = remote && !condition.synthetic && !macLocal ? sshIdentity(condition) : null;
    if (macLocal && !remoteMetadata) remoteMetadata = () => {
        const s = snapshot();
        return { ...s, memAvailablePercent: s.memoryPressureFreePercent, powerWatts: null, metadataSource: "mac-local" };
    };
    // Persistent sampler unless a test injects metadata/meter; a stale stream falls back to one synchronous probe.
    const sampler = identity && !remoteMetadata && !meter ? remoteSampler(remoteHost, identity) : null;
    let fallbacks = 0;
    remoteMetadata = remoteMetadata ?? (sampler ? () => {
        const sample = sampler.latest();
        if (sample) return { ...sample, metadataSource: "persistent-sampler" };
        fallbacks++;
        return { ...remoteSnapshot(remoteHost, identity), metadataSource: "synchronous-fallback" };
    } : identity ? () => remoteSnapshot(remoteHost, identity) : null);
    meter = meter ?? (sampler ? sampler.meter : identity ? remoteMeter(remoteHost, identity) : null);
    let running = false, released = false, failed = false;
    const events = [], ownIds = new Set();
    let previousSwap = null, growingSwap = 0, baseline = false;
    const retain = event => {
        events.push(event);
        if (event.type === "local_request_started") ownIds.add(event.requestId);
        record(event);
    };
    async function metadata(route, timeoutMs = 2000) {
        const response = await (fetcher ?? fetch)(condition.endpoint.replace(/\/v1$/, "") + route, {
            method: "GET", signal: AbortSignal.timeout(timeoutMs), redirect: "error" });
        if (!response.ok) {
            await response.body?.cancel();
            throw new Error(`local_metadata_http:${response.status}`);
        }
        const reader = response.body.getReader();
        const chunks = [];
        let size = 0;
        try {
            while (true) {
                const { done, value } = await reader.read();
                if (done) break;
                size += value.byteLength;
                if (size > LOCAL_METADATA_BYTES) throw new Error("local_metadata_overflow");
                chunks.push(value);
            }
        } finally {
            await reader.cancel();
        }
        try {
            return JSON.parse(Buffer.concat(chunks).toString("utf8"));
        } catch (error) {
            if (error instanceof SyntaxError) throw new Error("local_metadata_json_invalid");
            throw error;
        }
    }
    async function health(timeoutMs = 2000) {
        if (remote && condition.quiescenceProbe === "none")
            return { ok: true, activeRequests: null, quiescence: "unobservable (no probe on this runtime; dedicated box)" };
        if (remote && condition.quiescenceProbe === "props-load") {
            // Lucebox: GET /props -> load {slots, slots_busy, waiting}; queued requests count as active.
            const load = (await metadata("/props", timeoutMs))?.load;
            if (!load || !Number.isSafeInteger(load.slots_busy) || load.slots_busy < 0 ||
                !Number.isSafeInteger(load.waiting ?? 0) || (load.waiting ?? 0) < 0)
                throw new Error("local_health_identity_ambiguous");
            return { ok: true, activeRequests: load.slots_busy + (load.waiting ?? 0), quiescence: "props-load",
                slots: Number.isSafeInteger(load.slots) ? load.slots : null };
        }
        if (remote && condition.quiescenceProbe === "slots") {
            // llama.cpp-style /slots: an array of slots, each with a boolean is_processing.
            const value = await metadata("/slots", timeoutMs);
            if (!Array.isArray(value) || !value.length || value.some(slot => typeof slot?.is_processing !== "boolean"))
                throw new Error("local_health_identity_ambiguous");
            return { ok: true, activeRequests: value.filter(slot => slot.is_processing).length, quiescence: "slots" };
        }
        const value = await metadata("/health", timeoutMs);
        if (value.ok !== true || !Number.isSafeInteger(value.active_requests) || value.active_requests < 0)
            throw new Error("local_health_identity_ambiguous");
        return { ok: true, activeRequests: value.active_requests };
    }
    async function boundary() {
        if (released || clock() < condition.windowStartMs ||
            clock() >= condition.windowEndMs - LOCAL_LIMITS.cleanupSeconds * 1000)
            throw new Error("local_window_closed");
        const models = await metadata("/v1/models");
        if (!Array.isArray(models.data) || (remote ? !models.data.some(entry => entry?.id === condition.model) :
            models.data.length !== 1 || models.data[0].id !== condition.model))
            throw new Error("local_model_identity_ambiguous");
        const state = await health();
        if (remote) {
            // The client Mac is recorded only; gating uses the remote box (memory, swap growth).
            const client = (() => { try { return snapshot(); } catch (error) { return { error: error.message }; } })();
            let server;
            try { server = remoteMetadata ? remoteMetadata() : { synthetic: true, swapUsedBytes: 0, memAvailablePercent: 50 }; }
            catch (error) { throw new Error("remote_metadata_unavailable"); }
            server.swapUsedChangeBytes = previousSwap === null ? null : server.swapUsedBytes - previousSwap;
            growingSwap = server.swapUsedChangeBytes > 0 ? growingSwap + 1 : 0;
            previousSwap = server.swapUsedBytes;
            const resources = { condition: macLocal ? `mac-local ${condition.macLocalRuntime} on this Mac (shared with the client; not isolated)` :
                    `${condition.deployment}: dedicated remote box over Tailscale`,
                server, client, energyJoules: null };
            retain({ type: "local_boundary", atMs: clock(), model: condition.model, ...state, resources });
            // Sweep: up to N-1 other active requests are our own sibling streams; anything beyond is foreign.
            if (state.activeRequests !== null && state.activeRequests > (condition.sweepStreams ?? 1) - 1)
                throw new Error("local_endpoint_contention");
            if (!Number.isFinite(server.memAvailablePercent) || server.memAvailablePercent <= 5 || growingSwap >= 2 ||
                server.memoryPressureState === "critical")
                throw new Error("local_resource_pressure");
            return;
        }
        const resources = snapshot();
        resources.residentInfrastructure = structuredClone(condition.residentInfrastructure || []);
        if (resources.memoryPressureState === "warning") resources.condition = "contended/non-isolated";
        else if (resources.memoryPressureState === "normal" && resources.residentInfrastructure.length)
            resources.condition = "local-laptop, resident-idle background infrastructure; not fully isolated";
        if (!condition.synthetic && !Number.isFinite(resources.swapUsedBytes))
            throw new Error("local_swap_metadata_unavailable");
        resources.swapUsedChangeBytes = previousSwap === null ? null : resources.swapUsedBytes - previousSwap;
        growingSwap = resources.swapUsedChangeBytes > 0 ? growingSwap + 1 : 0;
        previousSwap = resources.swapUsedBytes ?? null;
        retain({ type: "local_boundary", atMs: clock(), model: condition.model, ...state, resources });
        if (state.activeRequests !== 0) throw new Error("local_endpoint_contention");
        if (!["normal", "warning", "critical"].includes(resources.memoryPressureState))
            throw new Error("local_memory_pressure_unavailable");
        if (resources.memoryPressureState === "critical" ||
            (resources.memoryPressureState === "warning" && condition.allowWarning !== true) ||
            resources.memoryPressureFreePercent <= 5 || growingSwap >= 2)
            throw new Error("local_resource_pressure");
        if (!baseline && !condition.synthetic) {
            baseline = true;
            const initialPressure = resources.memoryPressureState;
            for (let sample = 0; sample < 2; sample++) {
                await new Promise(resolve => setTimeout(resolve, 1000));
                await boundary();
                const latest = events.at(-1).resources;
                if (latest.swapUsedChangeBytes > 0 ||
                    (initialPressure === "warning" && latest.memoryPressureState !== "warning" &&
                     latest.memoryPressureState !== "normal"))
                    throw new Error("local_resource_baseline_unstable");
            }
        }
    }
    async function release() {
        const until = Math.min(clock() + LOCAL_LIMITS.cleanupSeconds * 1000, condition.windowEndMs);
        let state = null, error = null;
        while (clock() < until) {
            try {
                state = await health(Math.max(1, Math.min(2000, Math.floor(until - clock()))));
                if (state.activeRequests === 0 || (remote && condition.quiescenceProbe === "none")) break;
            } catch (failure) {
                error = failure.message;
                break;
            }
            await new Promise(resolve => setTimeout(resolve, 200));
        }
        released = true;
        if (sampler) sampler.stop();
        // Remote with no quiescence probe: idle is unobservable; drain rests on every owned request having
        // concluded client-side (response read or connection closed by the client deadline), disclosed.
        const unobservable = remote && condition.quiescenceProbe === "none" && state?.ok === true;
        const endpointIdle = unobservable ? null : state?.activeRequests === 0;
        // Required OWN-await post-commit: health idle does not inventory queued idle work or the
        // disconnect-monitor ACK, so only a validated HTTP 200 response acknowledges an owned request's
        // completion (even with a post-commit fault). HTTP error/timeout/invalid leaves completion UNKNOWN.
        const required = condition.postcommitRequired === true;
        const acknowledged = new Set(events.filter(event => event.type === "local_request_finished" &&
            event.httpStatus === 200 && PC_ACKNOWLEDGED.has(event.postcommitAcknowledgement))
            .map(event => event.requestId));
        const unacknowledged = [...ownIds].filter(id => !acknowledged.has(id));
        const completionKnown = !required || unacknowledged.length === 0;
        const receipt = { type: "local_window_released", atMs: clock(),
            owningSession: condition.owningSession ?? "synthetic",
            ownRequestIds: [...ownIds], endpointIdle,
            ownedRequestsDrained: (unobservable ? !running : endpointIdle) && completionKnown, error,
            ...(sampler ? { samplerFallbacks: fallbacks, samplerFailure: sampler.failure() } : {}),
            ...(remote ? { drainBasis: unobservable ? "client-concluded owned requests; server quiescence unobservable" :
                `observed idle via ${condition.quiescenceProbe}`, serverRestoration: "not applicable (bench never manages the remote server)" } : {}),
            ownedCompletion: { required, acknowledged: [...ownIds].filter(id => acknowledged.has(id)),
                unacknowledged, basis: required ? "literal HTTP 200 with awaited post-commit outcome per owned request" :
                    "stock comparator: health idle" },
            nativeRestoration: remote ? "not-applicable" : !completionKnown ? "blocked_unknown_owned_completion" :
                endpointIdle ? "observed_idle" : "unknown",
            ownershipLimit: "Health idle and exact response-id correlation are not authenticated exclusivity.",
            attempts: events.filter(event => event.type.startsWith("local_request_")) };
        retain(receipt);
        return receipt;
    }
    return {
        boundary, release,
        async run(options) {
            if (running || released || failed) throw new Error("local_window_concurrency_denied");
            running = true;
            try {
                const result = await localLoop({ ...options, condition, boundary, record: retain,
                    fetcher: fetcher ?? localFetch, clock, meter });
                if (result.status !== "completed") failed = true;
                return result;
            } catch (error) {
                failed = true;
                throw error;
            } finally {
                running = false;
            }
        }
    };
}
