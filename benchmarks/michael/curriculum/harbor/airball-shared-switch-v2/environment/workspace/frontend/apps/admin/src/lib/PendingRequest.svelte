<script>
  import Icon from './Icon.svelte';

  // One pending viewer request. The code is the defence against a rogue device (V-05): the owner must compare it
  // with the one on the screen being set up before approving. Every field is rendered as text.
  let { p, onapprove, ondeny, role = '' } = $props();

  const TYPES = { android_tv: 'TV', webos: 'TV', phone: 'Phone', android_phone: 'Phone', tablet: 'Tablet', browser: 'Browser', desktop: 'Computer' };
  const type = $derived(TYPES[String(p.capabilities?.device_type || '').toLowerCase().replace(/[- ]/g, '_')] || 'Unknown type');
  const left = $derived(p.expires_in >= 60 ? `${Math.ceil(p.expires_in / 60)} min` : `${Math.max(0, p.expires_in)} s`);
</script>

<div class="pending" data-testid="pending-request">
  <div class="ask">
    <span class="q">Does the screen show this code?</span>
    <div class="code big" aria-label={`Confirmation code ${p.code}`} data-testid="pending-code">{p.code}</div>
  </div>
  <div class="grow">
    <div class="who"><span class="dev-ic"><Icon name="user" /></span><b data-testid="pending-name">{p.name}</b> <span>is asking to watch</span></div>
    <dl class="facts xs">
      <dt>Address</dt><dd class="mono" data-testid="pending-address">{p.ip}</dd>
      <dt>Device</dt><dd data-testid="pending-type">{type}</dd>
      <dt>Browser</dt><dd data-testid="pending-agent">{p.user_agent || 'unknown'}</dd>
      <dt>Expires</dt><dd data-testid="pending-expiry">in {left}</dd>
    </dl>
    <div class="xs muted">Approve only if the code matches and you recognise the address.{role ? ` This device starts as ${role}.` : ''}</div>
    <div class="row">
      <button type="button" class="primary" onclick={onapprove}>Yes, it matches {p.code}</button>
      <button type="button" class="danger" onclick={ondeny}>Deny</button>
    </div>
  </div>
</div>

<style>
  .ask { display: grid; gap: var(--ab-s-2); justify-items: center; align-content: start; }
  .q { font-weight: var(--ab-fw-semi); text-align: center; }
  .code.big { display: block; padding: var(--ab-s-2) var(--ab-s-4); border-radius: var(--ab-r-md); background: var(--ab-ink-0); font-family: var(--ab-font-mono); font-weight: var(--ab-fw-bold); font-size: 2.25rem; letter-spacing: 0.08em; line-height: 1.2; font-variant-numeric: tabular-nums; }
  .grow { flex: 1; min-width: 220px; display: grid; gap: var(--ab-s-2); }
  .who { display: flex; align-items: center; gap: var(--ab-s-2); flex-wrap: wrap; overflow-wrap: anywhere; }
  .facts { display: grid; grid-template-columns: max-content minmax(0, 1fr); gap: 2px var(--ab-s-3); margin: 0; }
  .facts dt { color: var(--ab-text-3); }
  .facts dd { margin: 0; overflow-wrap: anywhere; }
</style>
