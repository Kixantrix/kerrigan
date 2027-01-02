<script>
  import { onMount, onDestroy } from 'svelte';
  import { request } from '@airball/api-client';
  import Icon from '../lib/Icon.svelte';

  let { onselected = () => {}, embedded = false, disabled = false } = $props();

  let cal = $state(null);
  let message = $state('');
  let failed = $state(false);
  let busy = $state(false);
  let timer;

  const job = $derived(cal?.job);
  const active = $derived(job?.state === 'running' || job?.state === 'paused');
  const last = $derived(job?.events?.length ? job.events[job.events.length - 1] : null);
  const steps = $derived((job?.events || []).filter((e) => e.type === 'step-done').length);
  const say = (text, bad = false) => { message = text; failed = bad; };

  async function load() {
    try { cal = await request('/api/calibration'); } catch (e) { say(e.message, true); }
  }

  async function start(mode) {
    busy = true;
    try {
      await request('/api/calibration/start', { method: 'POST', body: { mode } });
      say('');
    } catch (e) { say(e.message, true); }
    busy = false;
    await load();
  }

  async function control(action) {
    try { await request(`/api/calibration/${action}`, { method: 'POST', body: {} }); } catch (e) { say(e.message, true); }
    await load();
  }

  let wasActive = false;
  $effect(() => {
    if (wasActive && !active) onselected();
    wasActive = active;
  });

  onMount(() => { load(); timer = setInterval(load, 1500); });
  onDestroy(() => clearInterval(timer));
</script>

<svelte:element this={embedded ? 'div' : 'section'} class:card={!embedded} aria-labelledby="h-cal" data-testid="calibration">
  <div class="row sb">
    <svelte:element this={embedded ? 'h3' : 'h2'} id="h-cal">Calibration</svelte:element>
    {#if !active}
      <div class="row">
        <button type="button" onclick={() => start('heated')} disabled={disabled || busy || cal?.halted}><Icon name="bolt" small />Heated check</button>
        <button type="button" onclick={() => start('deep')} disabled={disabled || busy || cal?.halted} title="About 10 minutes">Deep check</button>
        <button type="button" class="primary" onclick={() => start('quick')} disabled={disabled || busy || cal?.halted}><Icon name="refresh" small />Re-calibrate</button>
      </div>
    {/if}
  </div>
  <p class="hint">
    Calibration measures each installed model on this PC's GPU, so enhancement never costs smooth playback. Viewers stay on the raw picture while it runs; recording continues.
    {cal ? `${cal.profiles} measurement${cal.profiles === 1 ? '' : 's'} stored.` : ''}
  </p>
  {#if cal?.halted}<p class="hint warn">Stopped at the PC: turn everything back on to calibrate.</p>{/if}
  {#if active}
    <div class="row sb" data-testid="calibration-running">
      <span class="chip brand"><span class="dot"></span>{job.state === 'paused' ? 'Paused' : 'Calibrating'} · {job.mode}</span>
      <span class="muted xs">{last?.model ? `${last.model} · ${last.format}` : 'Starting…'} · {steps} step{steps === 1 ? '' : 's'} done</span>
      <div class="row">
        {#if job.state === 'paused'}
          <button type="button" onclick={() => control('resume')}>Resume</button>
        {:else}
          <button type="button" onclick={() => control('pause')}>Pause</button>
        {/if}
        <button type="button" onclick={() => control('cancel')}>Cancel</button>
      </div>
    </div>
  {:else if job?.state === 'done'}
    <p class="ok" role="status">Calibration finished.</p>
  {:else if job?.state === 'cancelled'}
    <p class="muted" role="status">Calibration cancelled; finished steps were kept.</p>
  {:else if job?.state === 'failed'}
    <p class="err" role="alert" data-testid="calibration-error">{job.error}</p>
  {/if}
  {#if message}<p class={failed ? 'err' : 'muted'} role="alert">{message}</p>{/if}
  {#if cal && !cal.sources?.length}
    <p class="hint">No calibration clips yet: put <code>&lt;format&gt;.ts</code> recordings in the calibration clips folder next to settings (see docs/ui/calibration-attestation.md).</p>
  {/if}
</svelte:element>
