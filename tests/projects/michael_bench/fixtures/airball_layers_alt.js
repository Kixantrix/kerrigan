// Independent implementation of the scene-layer planner, written from TASK.md only (self-audit fixture).
export const MAX_LAYERS = 8;
export const FULL = Object.freeze({ x: 0, y: 0, w: 100, h: 100 });
export const NO_LAYERS = Object.freeze({ active: false, main: null, extras: [], note: "", mainAudible: true });
const BLOCKED = ["netflix.com", "nflxvideo.net", "disneyplus.com", "disney-plus.net", "hulu.com", "primevideo.com",
  "amazonvideo.com", "max.com", "hbomax.com", "peacocktv.com", "paramountplus.com", "tv.apple.com", "espn.com",
  "foxsports.com", "nfl.com", "sling.com", "fubo.tv"];
const MARKERS = ["widevine", "playready", "fairplay", "drm", "license", "licence", "encrypted", "ckc"];
const finite = (v) => typeof v === "number" && Number.isFinite(v);

export function decodeBudget(options = {}) {
  const { tv = false, native = false } = options;
  const cores = options.cores ?? globalThis.navigator?.hardwareConcurrency ?? 4;
  if (native) return 1;
  if (tv) return 2;
  if (cores >= 8) return 4;
  return cores >= 4 ? 3 : 2;
}

function channelId(layer, channel) {
  return [layer?.resolved_channel, layer?.source?.channel, channel].find((v) => v) || "";
}

export function layerStreamUrl(layer, channel) {
  const source = layer && layer.source ? layer.source : {};
  if (source.kind === "channel") {
    const id = channelId(layer, channel);
    return /^[A-Za-z0-9][A-Za-z0-9._-]{0,39}$/.test(id) ? "/v1/hls/raw/" + encodeURIComponent(id) + "/live.m3u8" : "";
  }
  if (source.kind !== "url_stream" || typeof source.url !== "string") return "";
  let u;
  try { u = new URL(source.url); } catch { return ""; }
  if (u.protocol !== "https:" || u.username !== "" || u.password !== "") return "";
  let host = u.hostname.toLowerCase();
  if (host.endsWith(".")) host = host.slice(0, -1);
  if (BLOCKED.some((b) => host === b || host.endsWith("." + b))) return "";
  const scanned = (u.pathname + "?" + u.search).toLowerCase();
  if (MARKERS.some((m) => scanned.includes(m))) return "";
  return u.href;
}

function rect(r) {
  let x = finite(r?.x) ? r.x : 0, y = finite(r?.y) ? r.y : 0, w = finite(r?.w) ? r.w : 100, h = finite(r?.h) ? r.h : 100;
  x = Math.max(0, Math.min(100, x)); y = Math.max(0, Math.min(100, y));
  return { x, y, w: Math.min(100 - x, Math.max(1, w)), h: Math.min(100 - y, Math.max(1, h)) };
}

export function planLayers(payload, { channel = "", budget = decodeBudget() } = {}) {
  if (!payload || !Array.isArray(payload.layers) || payload.layers.length === 0) return NO_LAYERS;
  const sorted = payload.layers.slice(0, MAX_LAYERS)
    .map((layer, i) => ({ layer, order: finite(layer?.order) ? layer.order : i, i }))
    .sort((a, b) => a.order - b.order || a.i - b.i);
  const onChannel = (e) => e.layer?.source?.kind === "channel" && channelId(e.layer, channel) === channel;
  const mainEntry = sorted.find((e) => e.layer.id === "main" && onChannel(e)) || sorted.find(onChannel);
  const main = mainEntry
    ? { id: mainEntry.layer.id, rect: rect(mainEntry.layer.rect), order: mainEntry.order,
        level: finite(mainEntry.layer.audio?.level) ? mainEntry.layer.audio.level : 1 }
    : { id: "main", rect: FULL, order: -1, level: 1 };
  const wanted = [];
  let blocked = 0;
  for (const e of sorted) {
    if (e === mainEntry || !e.layer.visible) continue;
    const url = layerStreamUrl(e.layer, channel);
    if (!url) { blocked++; continue; }
    const level = finite(e.layer.audio?.level) ? Math.max(0, Math.min(1, e.layer.audio.level)) : 0;
    wanted.push({ id: e.layer.id, url, kind: e.layer.source.kind, rect: rect(e.layer.rect), order: e.order,
      owner: e.layer.id === (payload.audio_owner ?? null), level, label: e.layer.label ?? "" });
  }
  const room = Math.max(0, budget - 1);
  const ranked = wanted.slice().sort((a, b) => (b.owner - a.owner) || (b.rect.w * b.rect.h - a.rect.w * a.rect.h) || (a.order - b.order));
  const keep = new Set(ranked.slice(0, room));
  const extras = wanted.filter((e) => keep.has(e));
  let note = "";
  if (wanted.length && !extras.length) note = "This device can show only the main picture, so the extra layers are hidden.";
  else if (extras.length < wanted.length) note = "This device can show only some of the extra layers at once.";
  else if (blocked) note = "A layer was skipped because its source is not allowed.";
  return { active: true, main, extras, note, mainAudible: !extras.some((e) => e.owner) };
}
