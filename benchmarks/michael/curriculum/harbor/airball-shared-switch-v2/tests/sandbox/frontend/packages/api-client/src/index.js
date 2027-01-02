// Same-origin client for the loopback control daemon. Mutations carry the CSRF token
// from /api/session, matching the existing control.html security model.
let csrfToken = '';

export async function request(url, options = {}) {
  const method = options.method || 'GET';
  const headers = { ...(options.headers || {}) };
  if (options.body !== undefined) {
    headers['Content-Type'] = 'application/json';
  }
  if (method !== 'GET' && method !== 'HEAD') {
    if (!csrfToken) csrfToken = (await request('/api/session')).csrf_token;
    headers['X-Gridiron-CSRF'] = csrfToken;
  }
  const response = await fetch(url, {
    method,
    headers,
    body: options.body === undefined ? undefined : JSON.stringify(options.body),
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(payload.error || `${response.status} ${response.statusText}`);
  return payload;
}

export * from './admin/recording.js';
export { fs } from './admin/fs.js';
export { favorites } from './admin/favorites.js';
export { rewind, keepRule } from './admin/rewind.js';
export { guide, coverageDays } from './admin/guide.js';
export { setup } from './admin/setup.js';
export { provision, mb } from './admin/provision.js';

export const api = {
  status: () => request('/api/status'),
  settings: () => request('/api/settings'),
  saveSettings: (settings) => request('/api/settings', { method: 'PUT', body: settings }),
  probeTuner: (url) => request('/api/tuner/probe', { method: 'POST', body: url ? { url } : {} }),
  storage: () => request('/api/storage'),
  buffers: () => request('/api/buffers'),
  scenes: () => request('/api/scenes'),
  adDetections: (gameId) => request(`/api/ads/detections?game_id=${encodeURIComponent(gameId)}`),
  saveScenes: (scenes) => request('/api/scenes', { method: 'PUT', body: { scenes } }),
  activateScene: (id) => request('/api/scenes/activate', { method: 'POST', body: { id } }),
  startRuntime: () => request('/api/runtime/start', { method: 'POST', body: {} }),
  stopRuntime: () => request('/api/runtime/stop', { method: 'POST', body: {} }),
};
