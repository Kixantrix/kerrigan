<script>
  import { onMount } from 'svelte';
  import { setup } from '@airball/api-client';
  import Icon from '../lib/Icon.svelte';
  import { wizard, refreshWizard } from '../lib/wizard.svelte.js';
  import { ui, openSearch } from '../lib/ui.svelte.js';

  let busy = $state(false);
  let message = $state('');
  let failed = $state(false);

  const startAtLogin = $derived(wizard.state?.start_at_login === true);

  async function toggleLogin() {
    busy = true;
    try {
      await setup.login(!startAtLogin);
      await refreshWizard();
      message = !startAtLogin ? 'Saved. Airball DVR will start when you sign in, quietly in the tray.' : 'Saved. Airball DVR will only start when you open it.';
      failed = false;
    } catch (e) { message = e.message; failed = true; }
    busy = false;
  }

  function away(e) { if (e.target.isConnected && !e.target.closest?.('.brandwrap')) ui.appMenuOpen = false; }
  function keys(e) {
    if (e.key !== 'Escape') return;
    ui.appMenuOpen = false;
    document.querySelector('[data-testid="app-menu-button"]')?.focus();
  }
  onMount(refreshWizard);
</script>

<svelte:window onclick={away} onkeydown={keys} onhashchange={() => (ui.appMenuOpen = false)} />

<div class="pop" role="dialog" aria-label="App menu" data-testid="app-menu">
  <h2 class="pt">App</h2>
  <div class="mi">
    <button type="button" role="switch" class="sw" class:on={startAtLogin} aria-checked={startAtLogin} aria-label="Start with this PC" onclick={toggleLogin} disabled={busy || !wizard.state} data-testid="login-switch"><span></span></button>
    <div><b>Start with this PC</b><span class="xs muted">Starts hidden in the tray so scheduled recordings still happen after a restart.</span></div>
  </div>
  <div class="mi" data-testid="awake-row">
    <span class="chip ok">Automatic</span>
    <div><b>Keep the PC awake while recording</b><span class="xs muted">Held while recording or while a device is watching; never while everything is stopped.</span></div>
  </div>
  <div class="mi" data-testid="updates-row">
    <span class="chip ok">Automatic</span>
    <div><b>Updates</b><span class="xs muted">Checked when the app starts and installed for you.</span></div>
  </div>
  {#if message}<p role="status" class={`xs ${failed ? 'err' : 'muted'}`} data-testid="login-message">{message}</p>{/if}
  <hr />
  <a class="mi link" href="#/setup"><Icon name="sliders" small /><b>Run first-run setup again</b></a>
  <button type="button" class="mi link" onclick={openSearch}><Icon name="search" small /><b>Search settings</b><span class="xs muted kbd">Ctrl K</span></button>
</div>

<style>
  .pop { position: absolute; z-index: 20; left: 0; top: calc(100% - 8px); width: min(340px, calc(100vw - 20px)); padding: var(--ab-s-3); border-radius: var(--ab-r-lg);
    background: var(--ab-ink-2); box-shadow: var(--ab-e-2, 0 8px 28px rgba(0,0,0,.5)), 0 0 0 1px var(--ab-line); display: grid; gap: var(--ab-s-2); }
  .pt { margin: 0 0 2px; font-size: var(--ab-fs-xs); color: var(--ab-text-3); text-transform: uppercase; letter-spacing: .04em; }
  .mi { display: flex; gap: 12px; align-items: flex-start; padding: 8px; border-radius: var(--ab-r-md); color: var(--ab-text); }
  .mi div { display: grid; gap: 2px; min-width: 0; }
  .mi.link { background: none; width: 100%; min-height: 40px; align-items: center; justify-content: flex-start; font-weight: var(--ab-fw-semi); }
  .mi.link:hover { background: rgba(255,255,255,.06); text-decoration: none; }
  .kbd { margin-left: auto; }
  hr { border: 0; border-top: 1px solid var(--ab-line); margin: 2px 0; width: 100%; }
  .sw { flex: none; width: 40px; height: 24px; min-height: 0; padding: 0; border-radius: 99px; background: var(--ab-ink-3); position: relative; box-shadow: inset 0 0 0 1px var(--ab-line); }
  .sw span { position: absolute; top: 3px; left: 3px; width: 18px; height: 18px; border-radius: 50%; background: var(--ab-text-2); transition: transform var(--ab-dur-base, 160ms); }
  .sw.on { background: var(--ab-brand); }
  .sw.on span { transform: translateX(16px); background: #fff; }
</style>
