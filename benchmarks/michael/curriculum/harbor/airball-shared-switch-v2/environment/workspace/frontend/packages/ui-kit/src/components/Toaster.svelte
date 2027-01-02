<script>
  import Icon from './Icon.svelte';
  import { toasts, dismiss } from '../toast.svelte.js';

  const ICON = { info: 'info', ok: 'check', warn: 'warn', rec: 'warn' };
</script>

<div class="toasts" role="region" aria-label="Notifications">
  {#each toasts as t (t.id)}
    <div class="toast {t.kind}" role={t.kind === 'rec' || t.kind === 'warn' ? 'alert' : 'status'}>
      <Icon name={ICON[t.kind] ?? 'info'} />
      <span class="msg">{t.message}</span>
      <button type="button" class="x" aria-label="Dismiss" onclick={() => dismiss(t.id)}><Icon name="x" size="sm" /></button>
    </div>
  {/each}
</div>

<style>
  .toasts {
    position: fixed; z-index: 50; left: 50%; transform: translateX(-50%);
    bottom: calc(var(--ab-s-5) + var(--ab-safe-y)); width: min(92vw, 480px);
    display: flex; flex-direction: column; gap: var(--ab-s-2); pointer-events: none;
  }
  .toast {
    pointer-events: auto; display: flex; align-items: center; gap: var(--ab-s-3);
    padding: var(--ab-s-3) var(--ab-s-4); border-radius: var(--ab-r-md); background: var(--ab-ink-2); box-shadow: var(--ab-e-2);
    animation: rise var(--ab-dur-base) var(--ab-ease);
  }
  .ok { color: var(--ab-ok); } .warn { color: var(--ab-warn); } .rec { color: var(--ab-rec); } .info { color: var(--ab-brand-hi); }
  .msg { flex: 1 1 auto; color: var(--ab-text); font-size: var(--ab-fs-sm); }
  .x { display: grid; place-items: center; width: var(--ab-target); height: var(--ab-target); margin: calc(var(--ab-s-2) * -1) calc(var(--ab-s-2) * -1) calc(var(--ab-s-2) * -1) 0;
    border: 0; border-radius: var(--ab-r-pill); background: transparent; color: var(--ab-text-2); cursor: pointer; }
  .x:hover { background: rgba(255, 255, 255, .08); }
  @keyframes rise { from { opacity: 0; transform: translateY(8px); } }
</style>
