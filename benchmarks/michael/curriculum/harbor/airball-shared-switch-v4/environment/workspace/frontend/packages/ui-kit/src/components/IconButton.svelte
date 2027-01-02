<script>
  import Icon from './Icon.svelte';

  /** Round icon-only button; `label` is required (it is the accessible name and the tooltip). */
  let { icon, label, variant = 'ghost', pressed, ...rest } = $props();
</script>

<button class="ib {variant}" type="button" aria-label={label} title={label} aria-pressed={pressed} {...rest}>
  <Icon name={icon} />
</button>

<style>
  .ib {
    display: inline-grid; place-items: center; width: var(--ab-target); height: var(--ab-target); padding: 0;
    border: 0; border-radius: var(--ab-r-pill); background: var(--ab-ink-3); color: var(--ab-text); cursor: pointer;
    transition: transform var(--ab-dur-fast) var(--ab-ease), box-shadow var(--ab-dur-fast) var(--ab-ease), background var(--ab-dur-fast);
  }
  .ib:hover { background: #283243; }
  .ib:focus-visible, :global(html[data-input='key']) .ib:focus { transform: scale(var(--ab-focus-lift)); }
  .ghost { background: transparent; }
  .ghost:hover { background: rgba(255, 255, 255, .08); }
  .primary { background: var(--ab-brand); color: #fff; }
  .danger { background: var(--ab-rec-soft); color: var(--ab-rec); }
  .ib[aria-pressed='true'] { background: var(--ab-brand-soft); color: var(--ab-brand-hi); }
</style>
