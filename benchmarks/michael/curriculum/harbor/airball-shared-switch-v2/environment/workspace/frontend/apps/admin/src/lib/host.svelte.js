// Shared host state for the shell: runtime status, the Stop switch, pending approvals and the viewer link.
// One poller serves the rail, the top bar and the pages that need a fresh value.
import { api, request, schedule, summarizeSchedule, provision } from '@airball/api-client';

export const host = $state({
  status: null,
  halt: null,
  pending: 0,
  pendingList: [], // GET /api/viewers pending rows, with the confirmation code (admin API only)
  queue: null,
  items: [], // raw schedule items for the Home page
  link: null,
  provision: null, // first-run components: what the daemon is downloading, installed or failed
  shell: null, // /api/shell/status: what is running right now (recording, streams, viewer listener)
  error: '',
});

let timer = null;
let users = 0;

export async function refreshHost() {
  const [status, halt, viewers, viewer, queue, shell, prov] = await Promise.allSettled([
    api.status(),
    request('/api/halt'),
    request('/api/viewers'),
    request('/api/viewer/status'),
    schedule.status(),
    request('/api/shell/status'),
    provision.status(),
  ]);
  host.provision = prov.status === 'fulfilled' ? prov.value : null;
  host.shell = shell.status === 'fulfilled' ? shell.value : null;
  if (status.status === 'fulfilled') { host.status = status.value; host.error = ''; }
  else host.error = status.reason.message;
  if (halt.status === 'fulfilled') host.halt = halt.value;
  host.queue = queue.status === 'fulfilled' ? summarizeSchedule(queue.value) : null;
  host.items = queue.status === 'fulfilled' ? queue.value.items || [] : [];
  host.pendingList = viewers.status === 'fulfilled' ? viewers.value.pending : [];
  host.pending = host.pendingList.length;
  const on = viewer.status === 'fulfilled' && viewer.value.running;
  if (!on) host.link = null;
  else if (!host.link || host.link.port !== viewer.value.port) {
    try { host.link = { ...(await request('/api/viewer/link')), port: viewer.value.port }; } catch { host.link = null; }
  }
}

export function startHostPolling() {
  users += 1;
  if (users === 1) { refreshHost(); timer = setInterval(refreshHost, 2000); }
  return () => {
    users -= 1;
    if (users === 0) { clearInterval(timer); timer = null; }
  };
}

export async function resolveViewer(p, approve) {
  await request(approve ? '/api/viewers/approve' : '/api/viewers/deny', { method: 'POST', body: { request_id: p.request_id } });
  await refreshHost();
}

export async function setHalted(halted) {
  host.halt = await request(halted ? '/api/halt/stop' : '/api/halt/resume', { method: 'POST', body: {} });
  await refreshHost();
}

export const refreshSchedule = refreshHost;
