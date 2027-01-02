<script>
  // ONE group: models' download state, a five-step quality scale (1 fastest .. 5 best) with Auto as a separate switch, and
  // calibration, which is where each step's capacity comes from. Until models are installed the group shows one calm state.
  import Icon from '../lib/Icon.svelte';
  import Calibration from './Calibration.svelte';

  let { quality = null, sel = null, prov = null, installed = 0, later = false, busy = false, onchoose = () => {}, onunpin = () => {},
    onretry = () => {}, onlater = () => {}, onrefresh = () => {}, notice = '' } = $props();

  const STEPS = ['1', '2', '3', '4', '5'];
  const BLURB = {
    1: 'Lightest sharpening. Easiest on a busy GPU.',
    2: 'A little sharper than the lightest.',
    3: 'Clearly sharper than the broadcast, with room to spare.',
    4: 'Sharper still; uses more of the GPU.',
    5: 'The sharpest picture. Leaves little spare GPU; the app steps down on its own if it can\'t keep up.',
  };
  const mb = (n) => (n / 1024 ** 2).toFixed(n < 10 * 1024 ** 2 ? 1 : 0);

  const rows = $derived(prov?.models || []);
  const total = $derived(rows.reduce((n, r) => n + r.size, 0));
  const done = $derived(rows.reduce((n, r) => n + Math.min(r.bytes_done, r.size), 0));
  const percent = $derived(total ? Math.round((done / total) * 100) : 0);
  const downloading = $derived(prov?.state === 'running' || rows.some((r) => r.status === 'downloading'));
  const problem = $derived(prov?.error || rows.find((r) => r.status === 'failed')?.error || null);
  // Enhancement needs at least one installed model. While we do not know yet, stay quiet rather than flash a warning.
  const known = $derived(prov !== null);
  const ready = $derived(known && (prov.installed > 0 || installed > 0));
  const allInstalled = $derived(known && prov.ready);

  const preference = $derived(quality?.preference || 'auto');
  const auto = $derived(preference === 'auto');
  const stops = $derived(STEPS.map((id) => quality?.stops?.find((s) => s.stop === id) || { stop: id, label: id, available: false }));
  const autoPick = $derived(quality?.stops?.find((s) => s.stop === 'auto'));
  const autoStep = $derived(auto && autoPick?.sha256 ? stops.find((s) => s.available && s.sha256 === autoPick.sha256)?.stop : null);
  const reachable = $derived(stops.filter((s) => s.available));
  const measured = (s) => (s.text || '').replace(/^[^:]+:\s*/, '');
  const rung = $derived(sel?.ladder?.find((r) => r.label === sel.current_rung));
  const pinned = $derived(sel?.mode === 'pinned');
  const measuredAt = $derived(Math.max(0, ...Object.values(sel?.models || {}).map((r) => r.measured_at || 0)));
  const when = (ts) => new Date(ts * 1000).toLocaleString();
  const capacity = (s) => (s.capacity_streams ? `${s.capacity_streams} stream${s.capacity_streams === 1 ? '' : 's'}` : '');

  function toggleAuto() {
    if (auto) {
      const nearest = reachable.find((s) => s.stop === autoStep) || reachable.find((s) => s.stop === '3') || reachable[reachable.length - 1];
      if (nearest) onchoose(nearest.stop);
    } else onchoose('auto');
  }
</script>

<section class="card spec" aria-labelledby="h-vsr" data-testid="vsr-status">
  <div class="row sb">
    <h2 id="h-vsr">Picture quality</h2>
    {#if ready && sel?.current_rung}
      <span class="chip accent" data-testid="vsr-rung"><Icon name="bolt" small />{rung?.label === 'raw' ? 'Raw picture now' : `Rung ${sel.current_rung} now`}</span>
    {:else if ready && allInstalled}
      <span class="chip ok" data-testid="models-ready"><Icon name="check" small />Models installed and verified</span>
    {/if}
  </div>

  {#if !known}
    <p class="muted" data-testid="vsr-loading">Looking at which models this version needs…</p>
  {:else}
    {#if !ready}
      <div class="calm" data-testid="enhancement-unavailable" id="h-provision">
        <b>Enhancement is unavailable until models download</b>
        <p class="muted">Recording and watching work without it. The app downloads the models by itself and checks each one before use; it keeps trying in the background.</p>
        {#if downloading}
          <progress max="100" value={percent} aria-label="Model download progress"></progress>
          <p class="muted xs num" data-testid="models-progress">{prov.installed} of {prov.total} installed · {mb(done)} of {mb(total)} MB</p>
        {:else}
          {#if problem}<p class="hint" role="status" data-testid="models-problem">{problem.message}{problem.fix ? ` ${problem.fix}` : ''}</p>{/if}
          <div class="row"><button type="button" class="primary" onclick={onretry} disabled={busy}><Icon name="refresh" small />Try again</button></div>
        {/if}
        {#if notice}<p class="err" role="alert">{notice}</p>{/if}
      </div>
    {:else if !allInstalled && prov.total > 0}
      <p class="hint" id="h-provision" data-testid="models-partial">
        {#if downloading}More models are downloading: {prov.installed} of {prov.total} installed ({percent}%).
        {:else}{prov.installed} of {prov.total} models installed.
          <button type="button" class="link" onclick={onretry} disabled={busy}>Download the rest</button>{/if}
      </p>
    {:else}
      <span id="h-provision"></span>
    {/if}

    <div class="group" class:off={!ready} aria-disabled={!ready}>
      <p class="muted">Choose how far to push this PC: sharper picture, or more headroom.</p>
      <div class="autop">
        <button type="button" role="switch" aria-checked={auto} aria-label="Auto" class="sw" class:on={auto} onclick={toggleAuto} disabled={busy || !ready || !quality} data-testid="quality-auto"><span></span></button>
        <div class="grow"><b>Auto</b>
          <span class="muted sm">Let the app choose and keep adjusting as your PC heats up or gets busy.</span></div>
      </div>

      {#if pinned && ready}
        <p class="hint warn" role="note" data-testid="vsr-pinned">A specific model is pinned under Advanced, so the choice below is not used until you go back to automatic.
          <button type="button" class="link" onclick={onunpin}>Go back to automatic</button></p>
      {/if}

      <div class="scale" role="radiogroup" aria-label="Picture quality, 1 fastest to 5 best" data-testid="quality-stops">
        {#each stops as s (s.stop)}
          {@const selected = !auto && preference === s.stop}
          <button type="button" role="radio" aria-checked={selected} class="stop" class:on={selected} class:used={autoStep === s.stop}
            disabled={busy || !ready || !s.available} onclick={() => onchoose(s.stop)} data-testid={`stop-${s.stop}`}
            title={s.available ? undefined : s.reason || ''}>
            <span class="num-badge" aria-hidden="true">{s.stop}</span>
            <span class="name">{s.label}</span>
            {#if selected}<span class="chip accent">Selected</span>{:else if autoStep === s.stop}<span class="chip brand">Auto is using this</span>{/if}
            {#if s.available}
              <span class="muted sm">{BLURB[s.stop]}</span>
              <span class="sm meas">{capacity(s)}{capacity(s) ? ' · ' : ''}{Math.round((s.ratio || 0) * 100)}% of real time</span>
              <code class="xs model" data-testid={`model-of-${s.stop}`}>{s.model}</code>
            {:else}
              <span class="muted xs" data-testid={`reason-${s.stop}`}>{ready && quality?.calibrated ? s.reason || 'Not available on this PC.' : ready ? 'Calibrate to see what this step means on this PC.' : ''}</span>
            {/if}
          </button>
        {/each}
      </div>

      <p class="muted xs" data-testid="vsr-explanation">
        {#if !ready}Enhancement is off until a model is installed.
        {:else if !sel}…
        {:else if !sel.gpu}No NVIDIA GPU was found, so playback stays on the raw picture.
        {:else if !sel.calibrated}Not calibrated yet: until then viewers stay on the raw picture.
        {:else}{sel.explanation}{#if sel.current_rung && sel.current_rung !== 'R0'} Stepped down for now to keep playback smooth.{/if}{/if}
        {#if sel?.gpu}<span data-testid="vsr-gpu"> {sel.gpu.name}.</span>{/if}
      </p>
      {#each ready ? sel?.warnings || [] : [] as w}<p class="hint warn" role="note">{w}</p>{/each}

      <div class="calwrap">
        <Calibration embedded disabled={!ready} onselected={onrefresh} />
        <div class="row xs muted" data-testid="measured">
          {#if measuredAt}<span>Last measured on this PC {when(measuredAt)}.</span>{:else}<span>This PC has not been measured yet.</span>{/if}
          {#if ready && !sel?.calibrated}
            <button type="button" class="link" onclick={onlater} data-testid="calibrate-later" aria-pressed={later}>
              {later ? 'Will calibrate automatically once there is enough video (cancel)' : 'Calibrate later'}
            </button>
          {/if}
        </div>
      </div>
    </div>
  {/if}
</section>

<style>
  .calm { padding: var(--ab-s-4); border-radius: var(--ab-r-md); background: var(--ab-ink-2); margin: var(--ab-s-3) 0; display: grid; gap: var(--ab-s-2); }
  .calm p { margin: 0; }
  progress { width: 100%; }
  .group { min-width: 0; }
  .group.off { opacity: .45; pointer-events: none; }
  .autop { display: flex; align-items: center; gap: var(--ab-s-3); padding: var(--ab-s-3); border-radius: var(--ab-r-md); background: var(--ab-ink-2); margin: var(--ab-s-3) 0; }
  .grow { flex: 1; display: grid; }
  .sw { width: 44px; min-height: 26px; height: 26px; padding: 2px; border-radius: 13px; background: var(--ab-ink-3); flex: none; display: flex; align-items: center; }
  .sw span { width: 20px; height: 20px; border-radius: 50%; background: var(--ab-text-2); transition: transform var(--ab-dur-base); }
  .sw.on { background: var(--ab-accent-soft); box-shadow: inset 0 0 0 1.5px var(--ab-accent); }
  .sw.on span { transform: translateX(18px); background: var(--ab-accent); }
  .scale { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: var(--ab-s-2); }
  .stop { white-space: normal; min-width: 0; display: flex; flex-direction: column; align-items: flex-start; gap: 6px; text-align: left; height: auto; padding: var(--ab-s-3); border-radius: var(--ab-r-md); background: var(--ab-ink-2); }
  .stop > * { max-width: 100%; white-space: normal; overflow-wrap: anywhere; }
  .stop.on { background: var(--ab-accent-soft); box-shadow: inset 0 0 0 1.5px var(--ab-accent); }
  .stop.used:not(.on) { box-shadow: inset 0 0 0 1.5px var(--ab-brand-hi); }
  .stop:disabled { opacity: .5; }
  .num-badge { width: 24px; height: 24px; border-radius: 50%; display: grid; place-items: center; background: var(--ab-ink-3); font-weight: var(--ab-fw-bold); font-size: var(--ab-fs-sm); }
  .on .num-badge { background: var(--ab-accent); color: var(--ab-ink-0); }
  .name { font-weight: var(--ab-fw-bold); }
  .meas { color: var(--ab-text); }
  .model { color: var(--ab-text-3); }
  .sm { font-size: var(--ab-fs-sm); }
  .calwrap { margin-top: var(--ab-s-4); padding-top: var(--ab-s-3); border-top: 1px solid var(--ab-line); }
  @media (max-width: 860px) { .scale { grid-template-columns: 1fr; } }
</style>
