<script>
  import { onMount, onDestroy } from 'svelte';
  import { api, request } from '@airball/api-client';
  import Icon from '../lib/Icon.svelte';
  import PendingRequest from '../lib/PendingRequest.svelte';
  import NetworkSettings from './NetworkSettings.svelte';
  import { refreshHost } from '../lib/host.svelte.js';
  import { parseHash } from '../lib/routes.js';

  let settings = $state(null);
  let viewer = $state(null); // GET /api/setup/viewer: running, port, url, qr_svg, address(es), firewall
  let pending = $state([]);
  let devices = $state([]);
  let controller = $state(null);
  let sessions = $state([]);
  let message = $state('');
  let failed = $state(false);
  let renaming = $state('');
  let nameDraft = $state('');
  let port = $state(8787);
  let advanced = $state(false);
  let timers = [];

  const TV_TYPES = ['android_tv', 'webos'];
  const say = (text, bad = false) => { message = text; failed = bad; };
  const channels = $derived(Object.fromEntries((settings?.games || []).map((g) => [g.game_id, g.label])));
  const sessionsOf = (id) => sessions.filter((s) => s.device_id === id);
  const deviceType = (d) => String(d.capabilities?.device_type || '').toLowerCase().replace(/[- ]/g, '_');
  const isTv = (d) => TV_TYPES.includes(deviceType(d)) || /tv|bravia|roku|fire|shield/i.test(d.name);
  const kind = (d) => (isTv(d) ? 'tv' : /phone|pixel|galaxy|android/i.test(d.name) ? 'phone' : 'laptop');
  const suggestedRole = (p) => (TV_TYPES.includes(String(p.capabilities?.device_type || '').toLowerCase().replace(/[- ]/g, '_')) ? 'Controller' : 'Viewer');
  const controllerName = $derived(controller ? devices.find((d) => d.id === controller.id)?.name || 'a device' : '');
  const roleNote = (d) => (d.role_source === 'host' ? 'Set by you' : isTv(d) ? 'Automatic: TVs are Controllers' : 'Automatic');
  const ago = (ts) => {
    if (!ts) return 'never';
    const s = Math.max(0, Math.round(Date.now() / 1000 - ts));
    return s < 60 ? 'just now' : s < 3600 ? `${Math.round(s / 60)} min ago` : s < 86400 ? `${Math.round(s / 3600)} h ago` : `${Math.round(s / 86400)} d ago`;
  };
  const watching = (s) => {
    const channel = s.selection?.channel ? (channels[s.selection.channel] || s.selection.channel) : '';
    const bits = [channel, s.selection?.scene ? `scene ${s.selection.scene}` : ''].filter(Boolean);
    return bits.length ? bits.join(' · ') : 'Nothing yet';
  };
  const quality = (s) => (s.state === 'vsr' ? 'Enhanced' : s.state === 'raw' ? 'Raw' : 'Idle');
  const fw = $derived(viewer?.firewall);

  async function loadViewers() {
    try {
      const [v, s] = await Promise.all([request('/api/viewers'), request('/api/viewers/sessions')]);
      pending = v.pending; devices = v.devices; controller = v.controller; sessions = s.sessions;
    } catch (e) { say(e.message, true); }
  }

  async function loadAccess() {
    try {
      settings = await api.settings();
      port = settings.viewer.port;
      viewer = await request('/api/setup/viewer');
    } catch (e) { say(e.message, true); }
  }

  async function setAccess(enabled) {
    try {
      const next = $state.snapshot(settings);
      next.viewer.enabled = enabled;
      next.viewer.port = Number(port);
      settings = await api.saveSettings(next);
      say(enabled ? 'Other devices on this network can now ask to watch.' : 'Viewer access is off. Nothing is reachable from your network.');
    } catch (e) { say(e.message, true); }
    await loadAccess();
    await refreshHost();
  }

  async function retryFirewall() {
    try { viewer = await request('/api/setup/network', { method: 'POST', body: { allow: true } }); } catch (e) { say(e.message, true); }
  }

  async function chooseAddress(address) {
    try { viewer = await request('/api/setup/viewer-address', { method: 'POST', body: { address } }); say(''); } catch (e) { say(e.message, true); }
    await refreshHost();
  }

  async function setCanSchedule(on) {
    try {
      const fresh = await api.settings();
      fresh.recording.viewers_can_schedule = on;
      settings = await api.saveSettings(fresh);
      say(on ? 'Viewers can add to the queue.' : 'Only Controllers can add to the queue.');
    } catch (e) { say(e.message, true); }
    await loadAccess();
  }

  async function act(path, body, text) {
    try {
      await request(path, { method: 'POST', body });
      say(text);
    } catch (e) { say(e.message, true); }
    await loadViewers();
    await refreshHost();
  }

  function startRename(d) { renaming = d.id; nameDraft = d.name; }
  async function saveRename(d) {
    await act('/api/viewers/rename', { device_id: d.id, name: nameDraft }, 'Renamed.');
    renaming = '';
  }

  async function copyLink() {
    try { await navigator.clipboard.writeText(viewer.url); say('Link copied.'); } catch { say('Copy failed; select the link and copy it.', true); }
  }

  function openForFocus() {
    if (parseHash(location.hash).focus === 'h-network') advanced = true;
  }

  onMount(() => {
    openForFocus();
    loadAccess(); loadViewers();
    timers = [setInterval(loadViewers, 2000), setInterval(loadAccess, 8000)];
  });
  onDestroy(() => timers.forEach(clearInterval));
</script>

<svelte:window onhashchange={openForFocus} />

<div class="pghead">
  <p>Only approved devices can watch. Nothing is shared with anything else on your network.</p>
  <span role="status" class={failed ? 'err' : 'ok'}>{message}</span>
</div>

{#if pending.length}
  <section aria-label="Pending approvals" class="stack" data-testid="pending">
    {#each pending as p (p.request_id)}
      <PendingRequest {p} role={suggestedRole(p)}
        onapprove={() => act('/api/viewers/approve', { request_id: p.request_id }, `Approved ${p.name}.`)}
        ondeny={() => act('/api/viewers/deny', { request_id: p.request_id }, `Denied ${p.name}.`)} />
    {/each}
  </section>
{/if}


<section class="card access" aria-labelledby="h-access" data-testid="viewer-access">
  {#if viewer?.running && viewer.url}
    {#if viewer.qr_svg}<div class="qr big" role="img" aria-label="QR code for the viewer link">{@html viewer.qr_svg}</div>{/if}
  {/if}
  <div class="stack grow">
    <h2 id="h-access">Watch on another device</h2>
    {#if viewer?.running && viewer.url}
      <p class="muted">Scan the code, or type this address in any browser on your network. The TV app finds this PC by itself.</p>
      <div class="urlbig" data-testid="viewer-link">
        <a class="mono" href={viewer.url} target="_blank" rel="noreferrer">{viewer.url}</a>
        <button type="button" onclick={copyLink}><Icon name="copy" small />Copy link</button>
      </div>
      {#if viewer.addresses?.length > 1}
        <label>Network address
          <select aria-label="Network address" value={viewer.address} onchange={(e) => chooseAddress(e.currentTarget.value)} data-testid="address-select">
            {#each viewer.addresses as a (a.address)}
              <option value={a.address}>{a.address} · {a.interface}{a.recommended ? ' (recommended)' : a.virtual ? ' (virtual or VPN)' : ''}</option>
            {/each}
          </select>
        </label>
        <span class="hint">Pick the one on the same network as your TV or phone.</span>
      {/if}
    {:else if viewer?.error}
      <p role="alert" class="err">{viewer.error}</p>
    {:else}
      <p class="muted">Turn this on to get a link and a QR code for phones, laptops and TVs on your home network.</p>
    {/if}
    {#if settings}
      <div class="row">
        <label class="check">
          <input name="viewer_enabled" type="checkbox" role="switch" checked={settings.viewer.enabled} onchange={(e) => setAccess(e.currentTarget.checked)} />
          Allow other devices on this network to watch
        </label>
        {#if viewer?.running}<span class="chip ok"><span class="dot"></span>On</span>{/if}
      </div>
    {/if}
    {#if viewer?.running}
      <p class="hint" data-testid="viewer-status">Viewer listener is on, port {viewer.port}. Local network only; this admin app stays on this PC.</p>
      {#if fw?.result?.ok === false}
        <div class="hint warn" role="note" data-testid="firewall-status">
          <b>Firewall: needs attention.</b> {fw.result.detail}. {fw.note}
          {#if fw.result.command || fw.command}<code class="cmd">{fw.result.command || fw.command}</code>{/if}
          <button type="button" onclick={retryFirewall}>Try again</button>
        </div>
      {:else}
        <p class="hint" data-testid="firewall-status"><Icon name="shield" small /> Firewall: {fw?.result?.ok ? fw.result.detail || 'allowed on private networks' : fw?.note || 'no change needed'}</p>
      {/if}
    {:else}
      <p class="hint" data-testid="viewer-status">Viewer listener is off. Nothing is reachable from your network.</p>
    {/if}
  </div>
</section>

<section class="card" aria-labelledby="h-devices">
  <div class="row sb">
    <h2 id="h-devices">Devices</h2>
    {#if controller}
      <span class="chip brand" data-testid="controlling-now"><Icon name="tv" small />Controlling now: {controllerName}</span>
    {:else if devices.length}
      <span class="chip" data-testid="controlling-now">No one is controlling right now</span>
    {/if}
  </div>
  {#if !devices.length}
    <p class="muted" data-testid="no-devices">No devices yet. Turn on viewer access, open the link on a device and approve it here.</p>
  {:else}
    <div class="tablewrap">
      <table data-testid="devices" class="devtable">
        <thead><tr><th>Device</th><th>Role</th><th>Watching</th><th>Priority</th><th></th></tr></thead>
        <tbody>
          {#each devices as d (d.id)}
            {@const live = sessionsOf(d.id)}
            <tr data-device={d.id}>
              <td data-l="Device">
                <div class="who">
                  <span class="dev-ic"><Icon name={kind(d)} /></span>
                  <div>
                    {#if renaming === d.id}
                      <form class="row" onsubmit={(e) => { e.preventDefault(); saveRename(d); }}>
                        <input aria-label="Device name" bind:value={nameDraft} maxlength="40" />
                        <button type="submit" class="primary">Save</button>
                        <button type="button" onclick={() => (renaming = '')}>Cancel</button>
                      </form>
                    {:else}
                      <b>{d.name}</b>
                    {/if}
                    <div class="xs muted">{d.last_ip || ''}{d.blocked ? ' · blocked' : ''} · {ago(d.last_seen)}</div>
                  </div>
                </div>
              </td>
              <td data-l="Role">
                <select class="role" aria-label={`Role for ${d.name}`} value={d.role}
                  onchange={(e) => act('/api/viewers/role', { device_id: d.id, role: e.currentTarget.value }, `${d.name} is now a ${e.currentTarget.value === 'controller' ? 'Controller' : 'Viewer'}.`)}>
                  <option value="controller">Controller</option>
                  <option value="viewer">Viewer</option>
                </select>
                <div class="xs muted" data-testid={`role-source-${d.id}`}>{roleNote(d)}{controller?.id === d.id ? ' · controlling now' : ''}</div>
              </td>
              <td data-l="Watching">
                {#each live as s (s.id)}
                  <div>{watching(s)} <span class={`chip ${s.state === 'vsr' ? 'accent' : ''}`}>{quality(s)}</span>
                    {#if s.indicator}<span class="chip warn">{s.indicator}</span>{/if}</div>
                {:else}
                  <span class="muted">Not watching</span>
                {/each}
              </td>
              <td data-l="Priority">
                <button type="button" aria-pressed={d.priority} aria-label={`Priority for ${d.name}`}
                  onclick={() => act('/api/viewers/priority', { device_id: d.id, priority: !d.priority }, d.priority ? 'Priority removed.' : 'Priority set.')}>
                  {d.priority ? 'Priority' : 'Normal'}
                </button>
              </td>
              <td class="act">
                <div class="row">
                  <button type="button" onclick={() => startRename(d)} aria-label={`Rename ${d.name}`}><Icon name="pencil" small />Rename</button>
                  <button type="button" onclick={() => act('/api/viewers/block', { device_id: d.id, blocked: !d.blocked }, d.blocked ? 'Unblocked.' : 'Blocked.')}>{d.blocked ? 'Unblock' : 'Block'}</button>
                  <button type="button" class="danger" onclick={() => act('/api/viewers/revoke', { device_id: d.id }, `Revoked ${d.name}.`)}>Revoke</button>
                </div>
              </td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>
    <p class="hint">Revoke forgets a device: it has to ask again. Block refuses its requests until you unblock it. Priority devices get the enhanced stream first when the GPU is busy.</p>
  {/if}
  <div class="explain">
    <div><b>Controller</b>Can change scene, channel and queue for what it is showing. TVs are Controllers by default, because the remote is their only input. Still needs your approval.</div>
    <div><b>Viewer</b>Watch only (can still scrub and turn captions or enhancement on and off for itself). Phones and browsers start as Viewers. Change any device here at any time.</div>
  </div>
</section>

<section class="card" aria-labelledby="h-schedule" data-testid="viewer-permissions">
  <h2 id="h-schedule">What viewers may do</h2>
  {#if settings}
    <label class="check">
      <input name="viewers_can_schedule" type="checkbox" role="switch" checked={settings.recording.viewers_can_schedule} onchange={(e) => setCanSchedule(e.currentTarget.checked)} />
      Viewers can add to the recording queue
    </label>
    <p class="hint">Controllers always can; a Viewer can only change what it added itself.</p>
  {/if}
</section>

<details class="adv" bind:open={advanced} data-testid="viewer-advanced">
  <summary><Icon name="gear" />Advanced: port and stream network<Icon name="down" small /></summary>
  <div class="body">
    {#if settings}
      <section class="card">
        <label>Viewer port
          <input name="viewer_port" type="number" min="1024" max="65535" bind:value={port}
            onchange={() => settings.viewer.enabled && setAccess(true)} />
        </label>
        <p class="hint">The port other devices connect to. Changing it changes the link and the QR code.</p>
      </section>
    {/if}
    <NetworkSettings />
  </div>
</details>

<style>
  .access { display: flex; gap: var(--ab-s-6); align-items: flex-start; flex-wrap: wrap; }
  .grow { flex: 1; min-width: 260px; }
  .qr.big { width: 220px; height: 220px; flex: none; }
  .urlbig { display: flex; align-items: center; gap: var(--ab-s-3); flex-wrap: wrap; padding: var(--ab-s-3) var(--ab-s-4); border-radius: var(--ab-r-md); background: var(--ab-ink-2); }
  .urlbig a { font-size: var(--ab-fs-lg, 1.15em); font-weight: var(--ab-fw-bold); overflow-wrap: anywhere; min-width: 0; }
  .cmd { display: block; margin: 6px 0; overflow-wrap: anywhere; white-space: pre-wrap; }
  .role { min-width: 130px; }
  .explain { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: var(--ab-s-4); margin-top: var(--ab-s-4); font-size: var(--ab-fs-sm); color: var(--ab-text-2); }
  .explain b { display: block; color: var(--ab-text); margin-bottom: 2px; }
  .adv > summary { list-style: none; cursor: pointer; display: flex; align-items: center; gap: 10px; min-height: 44px; padding: 0 var(--ab-s-4); font-weight: var(--ab-fw-semi); border-radius: var(--ab-r-lg); background: var(--ab-ink-1); box-shadow: var(--ab-e-1); }
  .adv > summary::-webkit-details-marker { display: none; }
  .adv > summary :global(.i:last-child) { margin-left: auto; transition: transform var(--ab-dur-base); }
  .adv[open] > summary :global(.i:last-child) { transform: rotate(180deg); }
  .body { display: grid; gap: var(--ab-s-4); margin-top: var(--ab-s-4); }
  @media (max-width: 720px) {
    .qr.big { width: 100%; max-width: 260px; height: auto; aspect-ratio: 1; margin: 0 auto; }
    .devtable thead { display: none; }
    .devtable, .devtable tbody, .devtable tr, .devtable td { display: block; width: 100%; }
    .devtable tr { padding: var(--ab-s-3) 0; border-top: 1px solid var(--ab-line); }
    .devtable td { border: 0; padding: 4px 0; }
    .devtable td[data-l]::before { content: attr(data-l); display: block; font-size: var(--ab-fs-xs); color: var(--ab-text-3); }
  }
</style>
