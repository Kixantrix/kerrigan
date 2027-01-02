// Admin client for the first-run wizard (`gridiron/routes/setup.py`, `setup_system.py`).
// The wizard only records progress here; tuner, storage, guide, models and calibration use their own existing routes.
import { request } from '../index.js';

const post = (path, body = {}) => request(path, { method: 'POST', body });

export const setup = {
  state: () => request('/api/setup'),
  mark: (step, status) => post('/api/setup/step', { step, status }),
  goto: (step) => post('/api/setup/goto', { step }),
  finish: () => post('/api/setup/finish'),
  reset: () => post('/api/setup/reset'),
  system: () => request('/api/setup/system'),
  /** Installs one dependency; the host refuses without `confirm: true`, which only a click may send. */
  install: (id) => post('/api/setup/install', { id, confirm: true }),
  storage: () => request('/api/setup/storage'),
  /** "Allow other devices on this network to watch?" Only `allow: true` turns the viewer listener on. */
  network: (allow) => post('/api/setup/network', { allow }),
  /** Choose which of this PC's LAN addresses the viewer link and QR use. */
  viewerAddress: (address) => post('/api/setup/viewer-address', { address }),
  viewer: () => request('/api/setup/viewer'),
  login: (enabled) => post('/api/setup/login', { enabled }),
  picture: () => request('/api/setup/picture'),
  /** Start recording now? Always creates the default scene on the first chosen channel; record: true also starts recording. */
  start: (record) => post('/api/setup/start', { record }),
  calibration: () => request('/api/setup/calibration'),
  /** action: start (quick screen on a clip from the recording buffer) | later (runs by itself once there is enough video) | now (cancel the wait). */
  calibrate: (action) => post('/api/setup/calibration', { action }),
  summary: () => request('/api/setup/summary'),
};
