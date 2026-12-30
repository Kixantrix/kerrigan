<script>
  import { ICONS } from '../icons.js';

  /** Icon name from the set in icons.js. Decorative unless `label` is given. */
  let { name, size = '', label = '' } = $props();
</script>

<svg class="i {size}" viewBox="0 0 24 24" role={label ? 'img' : undefined} aria-label={label || undefined} aria-hidden={label ? undefined : 'true'}>
  {@html ICONS[name] ?? ''}
</svg>
