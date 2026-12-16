import { randomUUID } from "node:crypto";
import { request as httpRequest } from "node:http";
import { performance } from "node:perf_hooks";

export const LOCAL_LIMITS = Object.freeze({
    inputTokens: 229376, contextTokens: 262144, outputTokens: 16384,
    inputBytes: 65536, templateTokensPerMessage: 256,
    empiricalInput: Object.freeze({ bytes: 98304, nativeTokens: 172032, maxTokensPerByte: 0.8742 * 1.1 }), responseBytes: 8388608, requests: 128, cleanupSeconds: 15,
    toolCallsPerResponse: 32
});

// Home-lab remote deployment (coordinator, 2026-11-30): an already-running OpenAI-compatible server on a
// dedicated Strix Halo box over Tailscale. The bench never starts, stops or reconfigures it.
// Hosts: MagicDNS short names ai-01..ai-09, their *.ts.net names, or Tailscale CGNAT IPv4 (100.64.0.0/10).
export const REMOTE_DEPLOYMENTS = Object.freeze(["home-strix", "home-strix-fullctx"]);
// home-strix-fullctx (coordinator, 2026-12-01): no input-JSON byte cap; the native 229,376-token guardrail governs.
export const NATIVE_TOKEN_BOUND = "native-token-v19";
// Context-limited servers (e.g. ds4 at 32K/64K): the input guardrail is the served context minus the output budget.
export const SERVER_CONTEXT_BOUND = "server-context-v20";
// Disclosed 32,768-output condition (coordinator, 2026-12-01): the input guardrail shrinks by the same amount, so the
// context margin is unchanged. Hitting 32,768 is runaway generation (a model failure), not a policy cap.
export const OUTPUT_CAP_32K = 32768;
export function outputLimit(condition) {
    return condition?.outputCap === OUTPUT_CAP_32K ? OUTPUT_CAP_32K : LOCAL_LIMITS.outputTokens;
}
export function inputGuardrail(condition) {
    return condition.inputBound === SERVER_CONTEXT_BOUND ?
        condition.serverContextTokens - outputLimit(condition) :
        LOCAL_LIMITS.inputTokens - (outputLimit(condition) - LOCAL_LIMITS.outputTokens);
}
export function nativeTokenEstimate(previous, inputBytes, messages) {
    // Proportional to the last native count with a 10% margin; before any native count, bytes/2.
    return previous === null ? Math.ceil(inputBytes / 2) + LOCAL_LIMITS.templateTokensPerMessage :
        Math.ceil(previous.inputTokens * inputBytes * 11 / (previous.inputBytes * 10)) +
        Math.max(0, messages - previous.messages) * LOCAL_LIMITS.templateTokensPerMessage;
}
export const REMOTE_QUIESCENCE = Object.freeze(["slots", "health-active", "props-load", "none"]);
export function remoteHostAllowed(host) {
    if (/^ai-0[1-9](\.[a-z0-9-]+\.ts\.net)?$/.test(host)) return true;
    const quad = /^100\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$/.exec(host);
    return !!quad && Number(quad[1]) >= 64 && Number(quad[1]) <= 127 && quad.slice(2).every(x => Number(x) <= 255);
}
// Runtime-native timing block (e.g. Lucebox usage.timings): finite numbers and booleans only, one nested level
// flattened as parent.child, bounded; never text. Absent is null (unknown), not zero.
export function runtimeTimings(value) {
    if (value === null || typeof value !== "object" || Array.isArray(value)) return null;
    const out = {};
    const keyOk = key => /^[A-Za-z0-9_]{1,40}$/.test(key);
    const add = (key, item) => {
        if (Object.keys(out).length < 48 && ((typeof item === "number" && Number.isFinite(item)) || typeof item === "boolean"))
            out[key] = item;
    };
    for (const [key, item] of Object.entries(value)) {
        if (!keyOk(key)) continue;
        if (item && typeof item === "object" && !Array.isArray(item)) {
            for (const [child, leaf] of Object.entries(item)) if (keyOk(child)) add(`${key}.${child}`, leaf);
        } else add(key, item);
    }
    return out;
}
export function isRemote(condition) { return REMOTE_DEPLOYMENTS.includes(condition?.deployment); }
// v26: a non-MTPLX runtime on this Mac (llama.cpp) driven through the remote (OpenAI-compatible) path. Loopback only,
// never the MTPLX port 8000; resources come from the local Mac snapshot (no ssh); energy unknown.
// v27: also a separately launched MTPLX server on another loopback port (never the user's MTPLX port 8000).
export const MAC_LOCAL_RUNTIMES = Object.freeze(["llama.cpp", "mtplx"]);
export function isMacLocal(condition) {
    return isRemote(condition) && MAC_LOCAL_RUNTIMES.includes(condition?.macLocalRuntime) &&
        condition?.remoteHost === "127.0.0.1";
}

export function validateLocalCondition(condition) {
    const endpoint = new URL(condition.endpoint);
    const remote = isRemote(condition);
    if (condition.historyReasoning !== undefined && (!(isRemote(condition) || condition.synthetic) ||
        condition.historyReasoning !== "drop-reasoning"))
        throw new Error("local_condition_denied");
    if (condition.toolCallIdRewrite !== undefined && (!(remote || condition.synthetic) || condition.toolCallIdRewrite !== "per-response-prefix"))
        throw new Error("local_condition_denied");
    if (condition.deployment !== undefined && !remote) throw new Error("local_condition_denied");
    if (endpoint.protocol !== "http:" || endpoint.username || endpoint.password || endpoint.pathname !== "/v1" ||
        endpoint.search || endpoint.hash ||
        (remote ? !(condition.synthetic || isMacLocal(condition) ? endpoint.hostname === "127.0.0.1" && endpoint.port !== "8000" :
            remoteHostAllowed(endpoint.hostname)) :
            endpoint.hostname !== "127.0.0.1" ||
            (condition.synthetic ? endpoint.port === "8000" : endpoint.port !== "8000")))
        throw new Error("local_endpoint_denied");
    // Remote servers are not MTPLX: no post-commit protocol; quiescence probe and ssh metadata host are frozen.
    // native-token-v19 (no byte cap, native 229,376-token guardrail): home-strix-fullctx, or the Mac native row (v21).
    if ((condition.deployment === "home-strix-fullctx" && condition.inputBound !== NATIVE_TOKEN_BOUND) ||
        (condition.inputBound === NATIVE_TOKEN_BOUND && ![undefined, "home-strix-fullctx"].includes(condition.deployment)))
        throw new Error("local_condition_denied");
    if (condition.inputBound === SERVER_CONTEXT_BOUND ? (condition.deployment !== "home-strix" ||
            !Number.isSafeInteger(condition.serverContextTokens) || condition.serverContextTokens < 16384 + 4096 ||
            condition.serverContextTokens > LOCAL_LIMITS.contextTokens) : condition.serverContextTokens !== undefined)
        throw new Error("local_condition_denied");
    if (remote && (condition.postcommitRequired === true || !REMOTE_QUIESCENCE.includes(condition.quiescenceProbe) ||
        (condition.macLocalRuntime !== undefined && !isMacLocal(condition)) ||
        (!condition.synthetic && (typeof condition.remoteHost !== "string" ||
            !(remoteHostAllowed(condition.remoteHost) || isMacLocal(condition)) ||
            condition.remoteHost !== endpoint.hostname.split(".")[0] && condition.remoteHost !== endpoint.hostname)) ||
        (condition.responseModel !== undefined && (typeof condition.responseModel !== "string" || !condition.responseModel))) ||
        (condition.sshIdentity !== undefined && (!remote || typeof condition.sshIdentity !== "string" ||
            !/^\/Users\/[A-Za-z0-9._-]+\/\.ssh\/homelab_ed25519$/.test(condition.sshIdentity))) ||
        (condition.thinkingTransport !== undefined && (!remote ||
            !["top-level", "top-level+chat_template_kwargs"].includes(condition.thinkingTransport))))
        throw new Error("local_condition_denied");
    if ((condition.outputCap !== undefined && condition.outputCap !== OUTPUT_CAP_32K) ||
        condition.limits?.inputTokens !== LOCAL_LIMITS.inputTokens - (outputLimit(condition) - LOCAL_LIMITS.outputTokens) ||
        condition.limits?.contextTokens !== LOCAL_LIMITS.contextTokens ||
        condition.limits?.outputTokens !== outputLimit(condition) ||
        typeof condition.model !== "string" || !condition.model ||
        !Number.isFinite(condition.requestSeconds) || condition.requestSeconds <= 0 ||
        condition.requestSeconds > (isRemote(condition) ? 2400 : 900) ||
        !Number.isFinite(condition.windowStartMs) || !Number.isFinite(condition.windowEndMs) ||
        condition.windowEndMs <= condition.windowStartMs ||
        // Optional per-request admission cutoff: every admitted request keeps its full deadline plus cleanup.
        (condition.admissionCutoffMs !== undefined && (!Number.isFinite(condition.admissionCutoffMs) ||
            condition.admissionCutoffMs > condition.windowEndMs - (condition.requestSeconds + 15) * 1000)) ||
        // The 3 h cap is the Mac guardrail; a dedicated home-lab box may run the full task set in one window.
        condition.windowEndMs - condition.windowStartMs > (isRemote(condition) ? 12 : 3) * 3600000 ||
        // concurrency is per stream (one owner = one sequential agent session). A concurrency sweep runs N such
        // streams side by side on a remote box; sweepStreams declares N so the others' requests are attributable.
        condition.concurrency !== 1 || condition.grading !== "after-window-release" ||
        (condition.sweepStreams !== undefined && (!isRemote(condition) || !Number.isSafeInteger(condition.sweepStreams) ||
            condition.sweepStreams < 1 || condition.sweepStreams > 16)) ||
        (!condition.synthetic && (condition.windowApproved !== true ||
            condition.setupAcknowledged !== true || typeof condition.owningSession !== "string" ||
            !/^[A-Za-z0-9_.:-]{1,40}$/.test(condition.requestNamespace || ""))))
        throw new Error("local_condition_denied");
}

// Loopback HTTP client for chat completions. Node's built-in fetch has a fixed 300 s headers timeout, which
// cut off a non-streamed Qwen generation at 306.9 s although the frozen request deadline is 600 s.
// node:http has no implicit client timeout; the caller's AbortSignal (the request deadline) governs.
// A remote home-lab host is admitted only when the caller passes the exact validated condition host.
export function localFetch(url, { method = "GET", headers = {}, body, signal, allowHost = null } = {}) {
    return new Promise((resolve, reject) => {
        const target = new URL(url);
        const host = target.hostname === "127.0.0.1" ? "127.0.0.1" :
            allowHost && target.hostname === allowHost && remoteHostAllowed(allowHost) ? allowHost : null;
        if (target.protocol !== "http:" || host === null)
            return reject(new Error("local_endpoint_denied"));
        const req = httpRequest({ host, port: target.port || 80, path: target.pathname + target.search,
            method, headers: { ...headers, ...(body === undefined ? {} : { "content-length": Buffer.byteLength(body) }) },
            signal, agent: false }, res => resolve({
                ok: res.statusCode >= 200 && res.statusCode < 300, status: res.statusCode,
                body: { [Symbol.asyncIterator]: async function* () {
                    try { for await (const part of res) yield part; }
                    catch (error) { throw signal?.aborted ? signal.reason : error; }
                }, cancel: async () => res.destroy() } }));
        // Match fetch semantics: an aborted request rejects with the signal's reason (TimeoutError at the deadline).
        req.on("error", error => reject(signal?.aborted ? signal.reason : error));
        if (body !== undefined) req.write(body);
        req.end();
    });
}

// Diagnostic-only projection of mtplx_stats.session_postcommit_snapshot, ported verbatim from Local AI evaluation
// prep's reviewed diagnostic_projection.py (sha256 a74fe0e4...2da84; schema 8f9dfd58...84e3bf); parity is proven on
// the reviewed fixtures, not unrestricted equivalence. Disclosed JS boundaries: JSON integral floats (3.0, 3e0) are
// counts here (Python: UNKNOWN); counts above Number.MAX_SAFE_INTEGER are UNKNOWN (Python keeps them). Typed values only:
// 0/false/null preserved; missing/invalid -> "UNKNOWN"; categories copied only when documented; error is
// presence-only. No exception text, session IDs, hashes, prefixes or cache strings are retained.
const PC_UNKNOWN = "UNKNOWN";
const PC_BOOLEANS = ["stored", "cache_hit", "ssd_cache_hit"];
const PC_COUNTS = ["prefix_len", "nbytes", "history_suffix_tokens", "cached_tokens", "suffix_tokens",
    "ssd_cached_tokens", "ssd_suffix_tokens"];
const PC_SECONDS = ["elapsed_s", "ssd_restore_s"];
const PC_MODES = new Set(["abandoned_foreground_busy", "abandoned_stale", "aborted", "async_error", "async_pending",
    "async_skipped", "disabled", "generation_final_exact", "generation_final_prefix", "generation_prompt_boundary",
    "retokenized_history", "skipped", "unsafe"]);
const PC_REASONS = new Set(["empty_boundary_prefix", "empty_generation_boundary", "estimated_oversized_snapshot",
    "gemma4_retokenized_postcommit_unsupported", "generated_token_mismatch", "generation_boundary_prefix_of_history",
    "generation_boundary_prefix_of_history_after_splice", "generation_final_state_unsafe",
    "missing_generation_final_state", "model_lock_busy_before_retokenized_commit", "model_lock_busy_past_deadline",
    "no_session_id", "prompt_boundary_before_unsafe_history", "prompt_boundary_retained",
    "sessionbank_snapshot_skipped", "stale_session_revision", "stats_footer_in_assistant_history", "token_identical",
    "token_identical_after_splice", "tool_rewrite_postcommit_disabled", "vision_keying_failed",
    "vision_session_cache_disabled", "vision_session_frontier_skip", "memory_pressure_critical",
    "foreground_preempted_postcommit", "postcommit_abort_requested", "stop_token_boundary_mismatch"]);
const PC_REASON_FAMILIES = ["async_postcommit_raised", "session_commit_error"];
const PC_CLEANUP_REASONS = new Set(["disabled", "model_lock_busy", "mlx_unavailable", "clear_cache_unavailable",
    "clear_cache_error", "stop_token_boundary_mismatch_postcommit_skipped"]);
const pcPlain = value => value !== null && typeof value === "object" && !Array.isArray(value);
function pcTyped(value, kind) {
    if (value === null) return null;
    if (kind === "bool") return typeof value === "boolean" ? value : PC_UNKNOWN;
    if (kind === "count") return Number.isSafeInteger(value) && value >= 0 ? value : PC_UNKNOWN;
    return typeof value === "number" && Number.isFinite(value) && value >= 0 ? value : PC_UNKNOWN;
}
function pcCategory(value, allowed, families = []) {
    if (value === null) return null;
    if (typeof value !== "string") return PC_UNKNOWN;
    if (allowed.has(value)) return value;
    for (const family of families) if (value.startsWith(family + ":")) return family;
    return PC_UNKNOWN;
}
function pcErrorPresent(mapping) {
    if (!Object.hasOwn(mapping, "error")) return PC_UNKNOWN;
    const value = mapping.error;
    if (value === null || typeof value === "boolean") return value;
    if (typeof value === "string") return Boolean(value);
    return PC_UNKNOWN;
}
// Post-commit outcome policy (Local AI setup, 2026-11-29; categories pending prep confirmation): a source-defined
// post-commit resource fault or failure/unknown-completion stops ALL further admissions under the existing global
// resource/harness fault policy, even after an HTTP 200 with native usage (which is retained). Documented
// stored=false skips, 0 and false are not failures. Absent snapshot = UNKNOWN, not a fault.
// Gate order (Local AI evaluation prep source policy, 2026-11-29; provisional pending source review):
// 1. any condition: critical pressure -> resource fault; async_error, exception reason families, or explicit
//    error presence (including nested cleanup) -> harness fault;
// 2. postcommitRequired only: terminal non-completion modes (pending/aborted/abandoned_*) -> unresolved fault;
// 3. positively documented stored=false skips continue, even without a mode;
// 4. postcommitRequired only: anything else not a positively identified completion -> unknown-completion fault.
// Stock async (postcommitRequired false): async_pending, absent and unknown are ordinary, not faults.
const PC_HARNESS_MODES = new Set(["async_error"]);
const PC_HARNESS_REASONS = new Set(["async_postcommit_raised", "session_commit_error"]);
const PC_UNRESOLVED_MODES = new Set(["async_pending", "aborted", "abandoned_stale", "abandoned_foreground_busy"]);
const PC_COMPLETED_MODES = new Set(["generation_prompt_boundary", "generation_final_exact", "generation_final_prefix",
    "retokenized_history"]);
// Literal top-level skip producers (pinned stock openai.py lines per prep): reason -> required raw mode
// (ABSENT = the mode key is not present at all; error must then also be absent).
const PC_SKIP_TABLE = new Map([["no_session_id", "ABSENT"], ["empty_boundary_prefix", "ABSENT"],
    ["vision_keying_failed", "ABSENT"], ["vision_session_cache_disabled", "ABSENT"],
    ["estimated_oversized_snapshot", "retokenized_history"], ["sessionbank_snapshot_skipped", "retokenized_history"],
    ["tool_rewrite_postcommit_disabled", "disabled"], ["gemma4_retokenized_postcommit_unsupported", "skipped"]]);
function pcDocumentedSkip(projection, raw) {
    if (projection.stored !== false || !pcPlain(raw) || !PC_SKIP_TABLE.has(projection.reason)) return false;
    const wanted = PC_SKIP_TABLE.get(projection.reason);
    if (wanted === "ABSENT") return !Object.hasOwn(raw, "mode") && !Object.hasOwn(raw, "error");
    return raw.mode === wanted;
}
export function postcommitFault(projection, required = false, raw = undefined) {
    const present = projection && projection.snapshot_state === "PRESENT";
    if (present) {
        if (projection.reason === "memory_pressure_critical") return "local_postcommit_memory_pressure_resource_fault";
        if (PC_HARNESS_MODES.has(projection.mode) || PC_HARNESS_REASONS.has(projection.reason) ||
            projection.error_present === true ||
            (pcPlain(projection.mlx_cache_cleanup) && projection.mlx_cache_cleanup.error_present === true))
            return "local_postcommit_harness_fault";
    }
    if (!required) return null;
    if (!present) return "local_postcommit_unknown_completion_fault";
    if (PC_UNRESOLVED_MODES.has(projection.mode) || projection.mode === "unsafe" ||
        projection.reason === "postcommit_abort_requested")
        return "local_postcommit_unresolved_completion_fault";
    if (projection.stored === true)  // completed methods only; a skip reason alongside is contradictory
        return PC_COMPLETED_MODES.has(projection.mode) && !PC_SKIP_TABLE.has(projection.reason)
            ? null : "local_postcommit_unknown_completion_fault";
    if (projection.stored === false)  // only an exact literal skip producer shape
        return pcDocumentedSkip(projection, raw) ? null : "local_postcommit_unknown_completion_fault";
    return "local_postcommit_unknown_completion_fault";  // stored null/UNKNOWN is not a completion
}

// Required OWN-await: whether a validated HTTP 200 acknowledges that the owned post-commit was awaited.
// Documented awaited failures (critical pressure, harness error) are acknowledged-but-faulted; unresolved
// or unknown/malformed completion metadata is NOT acknowledged, even though a finished event exists.
export const PC_ACKNOWLEDGED = new Set(["awaited_completed_or_documented_skip", "awaited_resource_fault",
    "awaited_harness_fault"]);
export function postcommitAcknowledgement(fault, required) {
    if (!required) return "not_required";
    return fault === null ? "awaited_completed_or_documented_skip" :
        fault === "local_postcommit_memory_pressure_resource_fault" ? "awaited_resource_fault" :
        fault === "local_postcommit_harness_fault" ? "awaited_harness_fault" :
        fault === "local_postcommit_unresolved_completion_fault" ? "unresolved" : "unknown";
}

export function projectPostcommitSnapshot(raw, present = true) {
    const result = { snapshot_state: pcPlain(raw) ? "PRESENT" : !present ? "ABSENT" : raw === null ? "NULL" : "INVALID" };
    const values = pcPlain(raw) ? raw : {};
    for (const [keys, kind] of [[PC_BOOLEANS, "bool"], [PC_COUNTS, "count"], [PC_SECONDS, "seconds"]])
        for (const key of keys) result[key] = Object.hasOwn(values, key) ? pcTyped(values[key], kind) : PC_UNKNOWN;
    result.mode = Object.hasOwn(values, "mode") ? pcCategory(values.mode, PC_MODES) : PC_UNKNOWN;
    result.reason = Object.hasOwn(values, "reason") ? pcCategory(values.reason, PC_REASONS, PC_REASON_FAMILIES) : PC_UNKNOWN;
    result.error_present = pcErrorPresent(values);
    const cleanup = values.mlx_cache_cleanup;
    result.mlx_cache_cleanup = pcPlain(cleanup) ? {
        cleared: Object.hasOwn(cleanup, "cleared") ? pcTyped(cleanup.cleared, "bool") : PC_UNKNOWN,
        elapsed_s: Object.hasOwn(cleanup, "elapsed_s") ? pcTyped(cleanup.elapsed_s, "seconds") : PC_UNKNOWN,
        reason: Object.hasOwn(cleanup, "reason") ? pcCategory(cleanup.reason, PC_CLEANUP_REASONS) : PC_UNKNOWN,
        error_present: pcErrorPresent(cleanup),
    } : Object.hasOwn(values, "mlx_cache_cleanup") && cleanup === null ? null : PC_UNKNOWN;
    return result;
}

async function boundedJson(response, signal) {
    if (!response.ok) {
        await response.body?.cancel();
        throw new Error(`local_http_status:${response.status}`);
    }
    let bytes = 0;
    const parts = [];
    for await (const part of response.body) {
        if (signal.aborted) throw new Error("local_request_aborted");
        bytes += part.length;
        if (bytes > LOCAL_LIMITS.responseBytes) throw new Error("local_response_overflow");
        parts.push(part);
    }
    try {
        return JSON.parse(Buffer.concat(parts).toString("utf8"));
    } catch (error) {
        if (error instanceof SyntaxError) throw new Error("local_response_json_invalid");
        throw error;
    }
}

const SAMPLING_KEYS = ["temperature", "top_p", "top_k", "min_p", "presence_penalty", "repetition_penalty"];

/** Tool calls the server left in text, in the documented Hermes/Qwen `<tool_call>` or bare JSON form. */
export function recoverToolCalls(content) {
    if (typeof content !== "string" || !content.includes("mb_action")) return [];
    const blocks = [...content.matchAll(/<tool_call>\s*([\s\S]*?)\s*<\/tool_call>/g)].map(m => m[1]);
    if (!blocks.length) {
        const trimmed = content.trim();
        if (trimmed.startsWith("{") && trimmed.endsWith("}")) blocks.push(trimmed);
    }
    const calls = [];
    for (const block of blocks) {
        let value;
        try { value = JSON.parse(block); } catch { return []; }
        const args = typeof value?.arguments === "string" ? (() => { try { return JSON.parse(value.arguments); }
            catch { return null; } })() : value?.arguments;
        if (value?.name !== "mb_action" || !args || typeof args !== "object" || Array.isArray(args)) return [];
        calls.push(args);
    }
    return calls.length <= 8 ? calls : [];  // text recovery keeps its v27 bound of 8 (unchanged in v28)
}

// Optional split tool shape (condition.toolShape === "split-v1"): the same single mb_action broker,
// exposed to the model as three single-purpose tools, closer to the stock CLI's view/edit/bash split.
// Each call maps back to exactly one mb_action request; the broker's limits and validation are unchanged.
const SPLIT_TOOLS = { read_file: "read", write_file: "write", run_file: "run" };

export function splitTools(tools) {
    const base = tools.find(tool => tool.function?.name === "mb_action");
    if (tools.length !== 1 || !base) throw new Error("local_tool_shape_requires_single_mb_action");
    const { op, data, offset, ...rest } = base.function.parameters.properties;
    const shared = base.function.description;
    const make = (name, purpose, properties, required) => ({ type: "function", function: { name,
        description: `${purpose} ${shared}`, parameters: { type: "object", additionalProperties: false,
            properties: { ...rest, ...properties }, required } } });
    return [
        make("read_file", "Read an allowed file (use offset to continue a long file).",
            offset ? { offset } : {}, ["path"]),
        make("write_file", "Write the full contents of an allowed file.", { data }, ["path", "data"]),
        make("run_file", "Run an allowed script file and return its output.", {}, ["path"])];
}

export function splitCallArgs(name, args) {
    const op = SPLIT_TOOLS[name];
    if (!op || !args || typeof args !== "object" || Array.isArray(args) || "op" in args)
        throw new Error("local_tool_contract_denied");
    return { op, ...args };
}

export async function localLoop({ condition, prompt, tools, execute, boundary, record, signal,
    fetcher = localFetch, clock = Date.now, monotonic = () => performance.now(), onStrictStop = null, meter = null }) {
    validateLocalCondition(condition);
    const remote = isRemote(condition);
    const remoteHost = remote ? new URL(condition.endpoint).hostname : null;
    const split = condition.toolShape === "split-v1";
    if (split) tools = splitTools(tools);
    const messages = [{ role: "user", content: prompt }];
    const sessionId = `${condition.requestNamespace || "mbr3-synthetic"}-${randomUUID()}`;
    let calls = 0, previous = null, strictStopped = false;
    while (true) {
        if (calls >= LOCAL_LIMITS.requests) throw new Error("local_request_budget");
        const now = clock();
        if (now < condition.windowStartMs || now >= condition.windowEndMs - 15000 || signal.aborted)
            throw new Error("local_window_closed");
        if (condition.admissionCutoffMs !== undefined && now >= condition.admissionCutoffMs)
            throw new Error("local_admission_cutoff");
        // Admission keeps the agreed 64 KiB JSON cap. The token estimate below is an UNVERIFIED
        // heuristic (runtime re-rendering is not bounded by added text); it is recorded, never used
        // to admit larger inputs. Exceeding the cap is input-admission-unavailable, not a model budget.
        const inputBytes = Buffer.byteLength(JSON.stringify({ messages, tools }));
        const inputTokenHeuristic = previous === null ? inputBytes + LOCAL_LIMITS.templateTokensPerMessage :
            previous.inputTokens + (inputBytes - previous.inputBytes) +
            (messages.length - previous.messages) * LOCAL_LIMITS.templateTokensPerMessage;
        // v13 monitored empirical admission PILOT (Local AI setup): 96 KiB JSON with native-count stops.
        // Not exact-token preflight certification; missing native usage already ends admissions.
        // v13c (Local AI setup, kirkland only): the same native-count stops at a 128 KiB JSON ceiling.
        const empirical = condition.inputBound === "empirical-v13" ? LOCAL_LIMITS.empiricalInput :
            condition.inputBound === "empirical-v13c" ? { ...LOCAL_LIMITS.empiricalInput, bytes: 131072 } :
            // v14 monitored empirical admission (Local AI setup, all tasks): 192 KiB JSON, same native stops.
            condition.inputBound === "empirical-v14" ? { ...LOCAL_LIMITS.empiricalInput, bytes: 196608 } :
            // v15 (Local AI setup, future windows): same cap and native stop; the byte ratio is ADVISORY (flagged only).
            condition.inputBound === "empirical-v15" ? { ...LOCAL_LIMITS.empiricalInput, bytes: 196608, ratioAdvisory: true } : null;
        const fullContext = condition.inputBound === NATIVE_TOKEN_BOUND || condition.inputBound === SERVER_CONTEXT_BOUND;
        const tokenEstimate = fullContext ? nativeTokenEstimate(previous, inputBytes, messages.length) : null;
        if (fullContext ? tokenEstimate > inputGuardrail(condition) :
            inputBytes > (empirical ? empirical.bytes : LOCAL_LIMITS.inputBytes) ||
            (!empirical && inputTokenHeuristic > inputGuardrail(condition)))
            throw new Error(fullContext ? "local_context_budget_token_guardrail" : "local_context_budget");
        await boundary({ expectedModel: condition.model, ownRequestId: null });
        const remaining = condition.windowEndMs - clock() - LOCAL_LIMITS.cleanupSeconds * 1000;
        if (remaining <= 0 || signal.aborted) throw new Error("local_window_closed");
        const requestId = `chatcmpl-${condition.requestNamespace || "mbr3-synthetic"}-${randomUUID()}`;
        const requestSignal = AbortSignal.any([signal, AbortSignal.timeout(
            Math.max(1, Math.floor(Math.min(condition.requestSeconds * 1000, remaining))))]);
        const sampling = Object.fromEntries(Object.entries(condition.sampling || {})
            .filter(([key, value]) => (SAMPLING_KEYS.includes(key) && Number.isFinite(value)) ||
                (key === "reasoning_effort" && ["low", "medium", "high"].includes(value)) ||
                (key === "enable_thinking" && typeof value === "boolean")));
        // Per-request server policy hints (Local AI setup source finding: Qwen on MTPLX 2.12.3 honours
        // metadata.tool_prompt_mode; native is required for a native-template benchmark). Allowlisted only.
        const metadata = condition.requestMetadata?.tool_prompt_mode === "native" ? { tool_prompt_mode: "native" } : null;
        // Remote runtimes (llama.cpp family) read thinking switches from chat_template_kwargs; the same frozen
        // values are mirrored there when the condition says so (disclosed), never altered or dropped.
        const templateKwargs = condition.thinkingTransport === "top-level+chat_template_kwargs" ?
            Object.fromEntries(["enable_thinking", "reasoning_effort"].filter(key => key in sampling)
                .map(key => [key, sampling[key]])) : null;
        const body = { model: condition.model, messages, tools, stream: false,
            max_tokens: outputLimit(condition), ...sampling, ...(metadata ? { metadata } : {}),
            ...(templateKwargs && Object.keys(templateKwargs).length ? { chat_template_kwargs: templateKwargs } : {}) };
        const started = clock();
        const startedMonotonic = monotonic();
        record({ type: "local_request_started", requestId, sessionId, startedMs: started,
            inputBytes, inputTokenHeuristic, ...(fullContext ? { nativeTokenEstimate: tokenEstimate } : {}),
            inputEstimate: "unverified heuristic (previous native input + added bytes + template margin); admission uses the 64 KiB cap" });
        let response, nativeUsage, limitsVerified, finishReason, httpStatus = null, energy = null;
        const metering = meter ? meter.start() : null;
        try {
            const httpResponse = await fetcher(condition.endpoint + "/chat/completions", {
                method: "POST", headers: { "content-type": "application/json", "x-mtplx-request-id": requestId,
                    "x-mtplx-session-id": sessionId },
                body: JSON.stringify(body), signal: requestSignal, redirect: "error",
                ...(remote ? { allowHost: remoteHost } : {})
            });
            httpStatus = httpResponse.status;
            // Required OWN-await: only a literal 200 can acknowledge owned completion (not any 2xx).
            if (condition.postcommitRequired === true && httpResponse.status !== 200) {
                await httpResponse.body?.cancel();
                throw new Error(`local_http_status:${httpResponse.status}`);
            }
            response = await boundedJson(httpResponse, requestSignal);
            // Remote servers need not echo x-mtplx-request-id; ownership there rests on the dedicated box,
            // concurrency 1 and the frozen quiescence probe (disclosed), with the served model name checked.
            if ((remote ? typeof response.id !== "string" : response.id !== requestId) ||
                response.model !== (remote ? condition.responseModel ?? condition.model : condition.model) ||
                response.choices?.length !== 1 || response.choices[0].message?.role !== "assistant")
                throw new Error("local_response_identity_or_shape");
            // Mac native 32K condition: the request, server, effective and decode caps must ALL be present and exactly
            // 32,768 on every response (212,992 input + 32,768 output < 262,144, so no context clamp can apply).
            // Absent, null, non-integer or different values stop the window; a silent clamp cannot mislabel the run.
            if (condition.outputCap === OUTPUT_CAP_32K && !isRemote(condition)) {
                const st = response.mtplx_stats;
                const caps = ["request_max_tokens", "server_max_response_tokens", "effective_max_tokens", "decode_lease_tokens"];
                if (st === null || typeof st !== "object" || Array.isArray(st) ||
                    caps.some(key => !Number.isSafeInteger(st[key]) || st[key] !== OUTPUT_CAP_32K))
                    throw new Error("local_server_output_cap_mismatch");
            }
            const usage = response.usage;
            const count = value => value === undefined ? null : value;
            nativeUsage = {
                inputTokens: count(usage?.prompt_tokens), outputTokens: count(usage?.completion_tokens),
                totalTokens: count(usage?.total_tokens),
                reasoningTokens: count(usage?.completion_tokens_details?.reasoning_tokens),
                cachedTokens: count(usage?.prompt_tokens_details?.cached_tokens)
            };
            if (Object.values(nativeUsage).some(value => value !== null &&
                (!Number.isSafeInteger(value) || value < 0)))
                throw new Error("local_native_usage_shape");
            limitsVerified = [nativeUsage.inputTokens, nativeUsage.outputTokens,
                nativeUsage.totalTokens].every(value => value !== null);
            if ((nativeUsage.inputTokens ?? 0) > inputGuardrail(condition) ||
                (nativeUsage.outputTokens ?? 0) > outputLimit(condition) ||
                (nativeUsage.totalTokens ?? 0) > LOCAL_LIMITS.contextTokens ||
                (limitsVerified && nativeUsage.totalTokens !== nativeUsage.inputTokens + nativeUsage.outputTokens) ||
                (nativeUsage.cachedTokens !== null && nativeUsage.inputTokens !== null &&
                    nativeUsage.cachedTokens > nativeUsage.inputTokens) ||
                (nativeUsage.reasoningTokens !== null && nativeUsage.outputTokens !== null &&
                    nativeUsage.reasoningTokens > nativeUsage.outputTokens))
                throw new Error("local_native_context_budget");
            const stats = {};
            // The server's own tool-parse and request-policy evidence (Local AI setup), when present.
            const parse = {};
            for (const key of ["tool_parser_source", "tool_parse_status", "tool_calls_emitted", "tool_parse_success",
                "tool_call_count", "tool_parse_fallback", "tool_parse_fallback_reason", "tool_parse_fallback_kind",
                "raw_tool_markup_suppressed", "tool_calls_truncated_by_length", "request_reasoning_effort",
                "request_enable_thinking", "tool_prompt_mode", "request_tool_prompt_mode", "tool_repair_applied",
                "attempts"]) {
                const value = response.mtplx_stats?.[key];
                if (["string", "number", "boolean"].includes(typeof value))
                    parse[key] = typeof value === "string" ? value.slice(0, 200) : value;
            }
            if (response.mtplx_stats != null && (typeof response.mtplx_stats !== "object" ||
                Array.isArray(response.mtplx_stats))) throw new Error("local_native_timing_shape");
            for (const key of ["prompt_eval_time_s", "new_prefill_tokens", "cached_tokens",
                "prefill_tok_s", "prefill_compute_tok_s", "prefill_wall_tok_s", "decode_elapsed_s",
                "decode_tok_s", "elapsed_s", "request_elapsed_s", "request_tok_s", "ttft_s",
                "reasoning_tokens", "answer_tokens"]) {
                const value = response.mtplx_stats?.[key];
                if (value != null && (typeof value !== "number" || !Number.isFinite(value) || value < 0 ||
                    (key.endsWith("_tokens") && !Number.isSafeInteger(value))))
                    throw new Error("local_native_timing_shape");
                stats[key] = value ?? null;
            }
            const wallMs = monotonic() - startedMonotonic;
            finishReason = response.choices[0].finish_reason ?? null;
            if (metering) energy = await meter.stop(metering);
            const pcRawAtFinish = response.mtplx_stats?.session_postcommit_snapshot;
            const pcProjection = projectPostcommitSnapshot(pcRawAtFinish,
                pcPlain(response.mtplx_stats) && Object.hasOwn(response.mtplx_stats, "session_postcommit_snapshot"));
            record({ type: "local_request_finished", requestId, wallMs, httpStatus,
                model: response.model, usage: usage ? nativeUsage : null, limitsVerified,
                finishReason, nativeStats: stats, nativeToolParse: parse,
                postcommitSnapshot: pcProjection,
                postcommitAcknowledgement: postcommitAcknowledgement(
                    postcommitFault(pcProjection, condition.postcommitRequired === true, pcRawAtFinish),
                    condition.postcommitRequired === true),
                // Reasoning channel shape (field, type, bytes) and the history policy applied to it; no content.
                reasoningChannel: Object.fromEntries(["reasoning_content", "reasoning", "thinking"].map(key => {
                    const value = response.choices[0].message?.[key];
                    return [key, value === undefined ? null : { type: Array.isArray(value) ? "array" : typeof value,
                        bytes: typeof value === "string" ? Buffer.byteLength(value) : null }];
                })),
                historyPolicy: condition.historyReasoning === "drop-reasoning" ?
                    "resend content and tool_calls verbatim; prior reasoning_content dropped (disclosed per-model policy)" :
                    "resend content, tool_calls and string reasoning_content verbatim",
                // Whether the runtime actually produced reasoning (thinking requested): channel text or native count.
                reasoningObserved: ["reasoning_content", "reasoning", "thinking"].some(key => {
                    const value = response.choices[0].message?.[key];
                    return typeof value === "string" ? value.length > 0 : Array.isArray(value) && value.length > 0;
                }) || (nativeUsage.reasoningTokens ?? 0) > 0,
                exploratoryInput: nativeUsage.inputTokens === null ? null : nativeUsage.inputTokens > 131072,
                tokensPerSecond: wallMs > 0 && nativeUsage.outputTokens !== null ?
                    nativeUsage.outputTokens * 1000 / wallMs : null,
                speedScope: "completion tokens / HTTP wall time, including prefill; interpret with boundary pressure/co-tenancy",
                prefillSeconds: stats.prompt_eval_time_s, decodeSeconds: stats.decode_elapsed_s,
                prefillTokensPerSecond: stats.prefill_compute_tok_s ?? stats.prefill_tok_s,
                decodeTokensPerSecond: stats.decode_tok_s, energyJoules: energy?.energyJoules ?? null,
                ...(remote ? { runtimeTimings: runtimeTimings(usage?.timings), responseTimings: runtimeTimings(response.timings),
                    serverResponseId: response.id.slice(0, 120), requestIdEchoed: response.id === requestId,
                    power: energy } : {}) });
        } catch (error) {
            if (metering && energy === null) energy = await meter.stop(metering).catch(() => null);
            record({ type: "local_request_failed", requestId, httpStatus, wallMs: monotonic() - startedMonotonic,
                reason: error.name === "TimeoutError" ? "deadline" : error.message,
                errorName: error.name ?? null, causeCode: error.cause?.code ?? error.code ?? null,
                causeMessage: typeof error.cause?.message === "string" ? error.cause.message.slice(0, 200) : null,
                aborted: requestSignal.aborted, abortReason: requestSignal.aborted ? String(requestSignal.reason?.name ?? requestSignal.reason) : null });
            throw error;
        }
        await boundary({ expectedModel: condition.model, ownRequestId: null });
        calls++;
        if (!limitsVerified) throw new Error("local_ambiguous_native_fit");
        const pcRaw = response.mtplx_stats?.session_postcommit_snapshot;
        const pcFault = postcommitFault(projectPostcommitSnapshot(pcRaw,
            pcPlain(response.mtplx_stats) && Object.hasOwn(response.mtplx_stats, "session_postcommit_snapshot")),
            condition.postcommitRequired === true, pcRaw);
        if (pcFault) throw new Error(pcFault);
        previous = { inputTokens: nativeUsage.inputTokens, inputBytes, messages: messages.length };
        const ratio = nativeUsage.inputTokens / inputBytes;
        if (empirical?.ratioAdvisory) {
            if (ratio > empirical.maxTokensPerByte)
                record({ type: "local_ratio_advisory_exceedance", requestId, inputBytes,
                    inputTokens: nativeUsage.inputTokens, cachedTokens: nativeUsage.cachedTokens, ratio,
                    limit: empirical.maxTokensPerByte, policy: "advisory (Local AI setup v15); not a stop" });
            if (nativeUsage.inputTokens > empirical.nativeTokens) throw new Error("local_native_admission_stop");
        } else if (empirical && (nativeUsage.inputTokens > empirical.nativeTokens ||
                          ratio > empirical.maxTokensPerByte))
            throw new Error("local_context_budget");
        if (finishReason === "length") return { calls, status: "output-cap", limitsVerified };
        const message = response.choices[0].message;
        let toolCalls = message.tool_calls || [];
        // v28: up to LOCAL_LIMITS.toolCallsPerResponse (32, disclosed; v27 and earlier: 8) tool calls in one response.
        // Each still goes through the broker as its own charged action, so the trial's action budgets bound them too.
        if (!Array.isArray(toolCalls)) throw new Error("local_tool_contract_denied");
        if (toolCalls.length > LOCAL_LIMITS.toolCallsPerResponse) throw new Error("local_parallel_tools_denied");
        // Disclosed condition flag: runtimes whose tool-call ids are unique only within one response (e.g. "call_0"
        // every turn) get them prefixed with the response index; ids are opaque, so history stays consistent.
        if (condition.toolCallIdRewrite === "per-response-prefix")
            toolCalls = toolCalls.map(call => call && typeof call === "object" && typeof call.id === "string" &&
                /^[A-Za-z0-9_-]{1,96}$/.test(call.id) ? { ...call, id: `r${calls}-${call.id}` } : call);
        messages.push({ role: "assistant", content: message.content ?? null,
            ...(toolCalls.length ? { tool_calls: toolCalls } : {}),
            // Disclosed per-model history policy: "drop-reasoning" omits prior reasoning_content from the resent history
            // (DeepSeek vendor guidance for multi-turn); the default resends it verbatim.
            ...(typeof message.reasoning_content === "string" && condition.historyReasoning !== "drop-reasoning" ?
                { reasoning_content: message.reasoning_content } : {}) });
        if (!toolCalls.length) {
            const content = typeof message.content === "string" ? message.content : "";
            const recovered = condition.toolCallRecovery === true ? recoverToolCalls(content) : [];
            // Bounded task-content diagnostic only (model text about the task; no credentials).
            record({ type: "local_final_reply", calls, finishReason, contentBytes: Buffer.byteLength(content),
                content: content.slice(0, 4096), toolMarkup: /<tool_call>|"name"\s*:\s*"mb_action"/.test(content),
                recoveredCalls: recovered.length });
            if (!recovered.length) return { calls, status: "completed", limitsVerified, ...(strictStopped ? {
                toolCallRecovered: true } : {}) };
            if (!strictStopped) {
                strictStopped = true;
                record({ type: "local_strict_stop", calls, atMs: clock() });
                if (onStrictStop) await onStrictStop();
            }
            messages[messages.length - 1] = { ...messages[messages.length - 1], content: null,
                tool_calls: recovered.map((args, index) => ({ id: `recovered-${calls}-${index}`, type: "function",
                    function: { name: "mb_action", arguments: JSON.stringify(args) } })) };
            for (const [index, args] of recovered.entries()) {
                const id = `recovered-${calls}-${index}`;
                const result = await execute(id, args);
                messages.push({ role: "tool", tool_call_id: id, content: toolText(result) });
            }
            continue;
        }
        const parsed = toolCalls.map(call => {
            if (call?.type !== "function" || typeof call.id !== "string" ||
                typeof call.function?.arguments !== "string" ||
                (split ? !(call.function.name in SPLIT_TOOLS) : call.function.name !== "mb_action"))
                throw new Error("local_tool_contract_denied");
            try {
                const args = JSON.parse(call.function.arguments);
                return [call.id, split ? splitCallArgs(call.function.name, args) : args];
            }
            catch (error) {
                if (error instanceof SyntaxError) throw new Error("local_tool_arguments_json_invalid");
                throw error;
            }
        });
        // Several calls in one response run one at a time, in call order, each charged as an action: the broker is one
        // sequential RPC channel with ordered action receipts, so concurrent execution is not proven safe. A rejected
        // call's error text returns to the model in its own tool message; results keep the calls' ids and order.
        const batchStarted = monotonic();
        let failures = 0;
        for (const [id, args] of parsed) {
            const result = await execute(id, args);
            if (result?.resultType === "failure") failures++;
            messages.push({ role: "tool", tool_call_id: id, content: toolText(result) });
        }
        record({ type: "local_tool_batch", calls, toolCalls: parsed.length, failures, toolMs: monotonic() - batchStarted });
    }
}

/** Stock-CLI parity: the model sees the tool's text result, not the RPC envelope. */
export function toolText(result) {
    return typeof result?.textResultForLlm === "string" ? result.textResultForLlm : JSON.stringify(result);
}
