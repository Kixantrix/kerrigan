// Admin client for the rewind window (GET/PUT /api/rewind, T-074) and the "keep everything from favorites" rule.
import { request } from '../index.js';

export const rewind = {
  get: () => request('/api/rewind'),
  save: (settings) => request('/api/rewind', { method: 'PUT', body: settings }),
};

export const keepRule = {
  projection: () => request('/api/recordings/keep-rule'),
  sync: () => request('/api/recordings/keep-rule/sync', { method: 'POST', body: {} }),
};
