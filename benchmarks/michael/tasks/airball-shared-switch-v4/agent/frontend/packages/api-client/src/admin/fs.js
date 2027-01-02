// Admin client for the folder chooser: the host's native dialog and the read-only folder browser (`gridiron/routes/fs_pick.py`).
import { request } from '../index.js';

export const fs = {
  /** Opens the host's folder dialog. Resolves {path} | {cancelled} | {unavailable, error}; rejects when one is already open. */
  pickFolder: (title, start = '') => request('/api/fs/pick-folder', { method: 'POST', body: { title, start } }),
  /** Folders under `path` ('' lists the drives), with `roots[]` and free space for the location. */
  browse: (path = '') => request(`/api/fs/browse?path=${encodeURIComponent(path)}`),
};
