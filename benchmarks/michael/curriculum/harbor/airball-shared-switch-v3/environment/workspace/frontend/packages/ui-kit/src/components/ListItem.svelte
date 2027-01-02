<script>
  import Icon from './Icon.svelte';

  /** Large focusable row: leading icon, title, optional detail, trailing chevron. Button, or link with `href`. */
  let { title, detail = '', icon = '', href = '', chevron = true, ...rest } = $props();
</script>

<svelte:element this={href ? 'a' : 'button'} class="item" {href} type={href ? undefined : 'button'} {...rest}>
  {#if icon}<span class="lead"><Icon name={icon} /></span>{/if}
  <span class="text">
    <b>{title}</b>
    {#if detail}<span class="detail">{detail}</span>{/if}
  </span>
  {#if chevron}<Icon name="chev" />{/if}
</svelte:element>

<style>
  .item {
    display: flex; align-items: center; gap: var(--ab-s-3); width: 100%; text-align: left;
    padding: var(--ab-s-4); min-height: calc(var(--ab-target) + 20px); border: 0; border-radius: var(--ab-r-lg);
    background: var(--ab-ink-2); box-shadow: var(--ab-e-1); color: var(--ab-text); font: inherit; cursor: pointer; text-decoration: none;
    transition: transform var(--ab-dur-fast) var(--ab-ease), box-shadow var(--ab-dur-fast) var(--ab-ease), background var(--ab-dur-fast);
  }
  .item:hover { background: var(--ab-ink-3); text-decoration: none; }
  .item:focus-visible, :global(html[data-input='key']) .item:focus { transform: scale(var(--ab-focus-lift)); background: var(--ab-ink-3); }
  .lead { width: 44px; height: 44px; border-radius: 12px; background: var(--ab-ink-3); display: grid; place-items: center; color: var(--ab-brand-hi); flex: none; }
  .text { display: flex; flex-direction: column; flex: 1 1 auto; min-width: 0; }
  .detail { color: var(--ab-text-2); font-size: var(--ab-fs-sm); font-weight: var(--ab-fw-regular); }
</style>
