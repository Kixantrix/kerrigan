// Admin client for first-run components (`gridiron/routes/provision.py`): what the daemon downloads into its own data folder.
import { request } from '../index.js';

const post = (path, body = {}) => request(path, { method: 'POST', body });

export const provision = {
  status: () => request('/api/provision'),
  /** Begin or resume the downloads. `includeGpu` (optional) opts the NVIDIA enhancement runtime in or out. */
  start: (includeGpu) => post('/api/provision/start', includeGpu === undefined ? {} : { include_gpu: includeGpu }),
  cancel: () => post('/api/provision/cancel'),
  /** Repair one component: remove it and fetch it again. */
  reinstall: (id) => post('/api/provision/reinstall', { id }),
};

export const mb = (bytes) => (bytes >= 1e9 ? `${(bytes / 1e9).toFixed(1)} GB` : `${Math.max(1, Math.round(bytes / 1e6))} MB`);
