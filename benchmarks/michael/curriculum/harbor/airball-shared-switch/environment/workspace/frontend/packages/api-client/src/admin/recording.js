// Admin client for the recording library, the shared schedule and the recording folder helpers.
// Everything here is a thin wrapper over routes that exist on the host: /api/recordings/*, /api/schedule/*.
import { request } from '../index.js';

export const GB = 1000 ** 3;

export const recording = {
  library: () => request('/api/recordings'),
  saveSettings: (settings) => request('/api/recordings/settings', { method: 'PUT', body: settings }),
  lock: (id, locked) => request('/api/recordings/lock', { method: 'POST', body: { id, locked } }),
  remove: (id) => request('/api/recordings/delete', { method: 'POST', body: { id } }),
  checkFolder: (folder) => request('/api/recordings/folder/check', { method: 'POST', body: { folder } }),
  browse: (path) => request('/api/recordings/folder/browse', { method: 'POST', body: { path } }),
};

export const schedule = {
  status: () => request('/api/schedule'),
  add: (item) => request('/api/schedule', { method: 'POST', body: item }),
  cancel: (id) => request('/api/schedule/cancel', { method: 'POST', body: { id } }),
  resolve: (id, action, channel = '') => request('/api/schedule/resolve', { method: 'POST', body: { id, action, channel } }),
};

/** Schedule states that still matter to the admin: recording now, waiting, or in conflict. */
export const LIVE_STATES = ['recording', 'conflict', 'scheduled'];

/** "Recording 1, next at 9:00 PM" for the rail; empty when nothing is queued. */
export function summarizeSchedule(status, now = Date.now() / 1000) {
  const items = (status?.items || []).filter((i) => LIVE_STATES.includes(i.state));
  const upcoming = items
    .filter((i) => i.state !== 'recording' && i.window[0] > now)
    .sort((a, b) => a.window[0] - b.window[0]);
  return {
    recording: items.filter((i) => i.state === 'recording').length,
    scheduled: items.filter((i) => i.state === 'scheduled').length,
    conflicts: items.filter((i) => i.state === 'conflict').length,
    nextStart: upcoming.length ? upcoming[0].window[0] : null,
    nextTitle: upcoming.length ? upcoming[0].title || `Channel ${upcoming[0].channel}` : '',
  };
}

const overlaps = (a, b) => a.window[0] < b.window[1] && b.window[0] < a.window[1];

/**
 * Tuner timeline: each non-conflicting item goes on a lane (a tuner) by its padded window; a recording of a channel the
 * live buffer already holds rides that channel's lane (the stream is shared). Conflicting items come back separately
 * so they can be drawn flagged, never hidden.
 */
export function buildTimeline(status, from, to) {
  const buffering = status?.buffering || [];
  const lanes = Array.from({ length: status?.tuners || 0 }, (_, n) => ({ tuner: n + 1, buffer: buffering[n] || '', items: [] }));
  const items = (status?.items || [])
    .filter((i) => LIVE_STATES.includes(i.state) && i.window[1] > from && i.window[0] < to)
    .sort((a, b) => a.window[0] - b.window[0]);
  const unplaced = [];
  for (const item of items) {
    if (item.state === 'conflict') { unplaced.push(item); continue; }
    const free = (l) => !l.items.some((o) => overlaps(o, item));
    const target = lanes.find((l) => l.buffer === item.channel && free(l)) || lanes.find(free);
    if (target) target.items.push(item); else unplaced.push(item);
  }
  return { from, to, lanes, unplaced };
}

/** Peak number of distinct channels at once (live buffering counts) across the live schedule. */
export function tunersAtPeak(status) {
  const buffering = status?.buffering || [];
  const items = (status?.items || []).filter((i) => i.state === 'recording' || i.state === 'scheduled');
  let best = new Set(buffering).size;
  for (const t of new Set(items.map((i) => i.window[0]))) {
    const channels = new Set(buffering);
    for (const i of items) if (i.window[0] <= t && t < i.window[1]) channels.add(i.channel);
    best = Math.max(best, channels.size);
  }
  return best;
}
