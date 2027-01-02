<script>
  // Grader fixture: the Picture quality group with held-out props; records what it asks the app to choose.
  import PictureQuality from '../frontend/apps/admin/src/routes/PictureQuality.svelte';
  const props = window.__props || {};
  const choices = [];
  window.__mb = { choices };
</script>

<PictureQuality {...props} onchoose={(stop) => choices.push(stop)} />
