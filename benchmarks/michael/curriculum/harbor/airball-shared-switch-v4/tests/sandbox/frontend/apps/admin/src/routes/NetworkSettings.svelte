<script>
  // Settings that used to be on the Settings page: how the stream is delivered. They now sit on Viewers.
  import { onMount } from 'svelte';
  import { SettingsForm } from '../lib/settings.svelte.js';

  const form = new SettingsForm(['transport']);
  onMount(form.load);
</script>

<section class="card" aria-labelledby="h-network" data-testid="network-settings">
  <h2 id="h-network">Network</h2>
  {#if !form.settings}
    <p class={form.failed ? 'err' : 'muted'}>{form.message || 'Loadingâ€¦'}</p>
  {:else}
    <form class="stack" oninput={form.touch} onsubmit={(e) => { e.preventDefault(); form.save(); }}>
      <div class="grid">
        <label>Stream bind address
          <input name="bind_host" bind:value={form.settings.transport.bind_host} placeholder="auto (LAN address)" />
        </label>
        <label>Stream port
          <input name="port" type="number" bind:value={form.settings.transport.port} />
        </label>
        <label>Bitrate (Mbps)
          <input name="bitrate_mbps" type="number" min="10" max="100" bind:value={form.settings.transport.bitrate_mbps} />
        </label>
        <label>Segment length (s)
          <input name="segment_seconds" type="number" step="0.01" bind:value={form.settings.transport.segment_seconds} />
        </label>
      </div>
      <p class="hint">The control UI itself stays on this PC (loopback). Letting other devices watch is under Viewer access above.</p>
      <div class="row">
        <button class="primary" type="submit" disabled={!form.dirty}>Save settings</button>
        <button type="button" onclick={form.load}>Revert</button>
        <span role="status" class={form.failed ? 'err' : 'ok'}>{form.message}</span>
      </div>
    </form>
  {/if}
</section>
