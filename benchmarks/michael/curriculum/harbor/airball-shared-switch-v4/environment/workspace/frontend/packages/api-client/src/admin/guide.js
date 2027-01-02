// Admin guide settings adapter for the host's `/api/guide/{status,settings,refresh}` routes (`gridiron/routes/guide_admin.py`).
// The cloud fetch sends the tuner's DeviceAuth to SiliconDust, so the host refuses `enabled: true` unless the same
// request carries `consent: true`; only `enable()` sends it, and the page calls it after the user ticks the consent box.
// If the routes are missing, `status()` reports `available: false`.
import { request } from '../index.js';

export const guide = {
  /** GuideService.status() plus `available`. */
  async status() {
    try {
      return { available: true, ...(await request('/api/guide/status')) };
    } catch (e) {
      return { available: false, error: e.message };
    }
  },
  /** Partial update: { enabled?, interval_hours?, categories? }. Turning the guide on goes through `enable()`. */
  configure: (settings) => request('/api/guide/settings', { method: 'PUT', body: settings }),
  /** Turn the guide on with explicit consent to send the tuner's DeviceAuth to SiliconDust. */
  enable: () => request('/api/guide/settings', { method: 'PUT', body: { enabled: true, consent: true } }),
  refresh: () => request('/api/guide/refresh', { method: 'POST', body: {} }),
};

/** Days of schedule the cached guide actually covers from now (the paid guide reaches ~14, the free window ~2). */
export function coverageDays(coveredUntil, now = Date.now() / 1000) {
  return coveredUntil && coveredUntil > now ? Math.round(((coveredUntil - now) / 86400) * 10) / 10 : 0;
}
