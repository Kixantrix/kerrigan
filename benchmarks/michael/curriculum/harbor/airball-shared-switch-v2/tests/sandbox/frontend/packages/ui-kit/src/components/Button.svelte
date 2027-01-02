<script>
  import Icon from './Icon.svelte';

  /**
   * variant: default | primary | danger | ghost. Pass `href` to render a link that looks like a button.
   * `icon` shows a leading icon; `children` is the label.
   */
  let { variant = 'default', icon = '', href = '', block = false, children, ...rest } = $props();
</script>

{#if href}
  <a class="btn {variant}" class:block {href} {...rest}>
    {#if icon}<Icon name={icon} />{/if}{@render children?.()}
  </a>
{:else}
  <button class="btn {variant}" class:block type="button" {...rest}>
    {#if icon}<Icon name={icon} />{/if}{@render children?.()}
  </button>
{/if}

<style>
  .btn {
    display: inline-flex; align-items: center; justify-content: center; gap: var(--ab-s-2);
    min-height: var(--ab-target); padding: 0 var(--ab-s-4); border: 0; border-radius: var(--ab-r-md);
    background: var(--ab-ink-3); color: var(--ab-text); font: inherit; font-weight: var(--ab-fw-semi);
    cursor: pointer; text-decoration: none; max-width: 100%;
    transition: transform var(--ab-dur-fast) var(--ab-ease), box-shadow var(--ab-dur-fast) var(--ab-ease), background var(--ab-dur-fast);
  }
  .btn:hover { background: #283243; text-decoration: none; }
  .btn:focus-visible, :global(html[data-input='key']) .btn:focus { transform: scale(var(--ab-focus-lift)); }
  .primary { background: var(--ab-brand); color: #fff; }
  .primary:hover { background: #4a7de8; }
  .danger { background: var(--ab-rec-soft); color: var(--ab-rec); }
  .danger:hover { background: rgba(255, 90, 95, .26); }
  .ghost { background: transparent; }
  .ghost:hover { background: rgba(255, 255, 255, .08); }
  .block { width: 100%; }
  .btn[disabled], .btn[aria-disabled='true'] { opacity: .5; cursor: default; pointer-events: none; }
</style>
