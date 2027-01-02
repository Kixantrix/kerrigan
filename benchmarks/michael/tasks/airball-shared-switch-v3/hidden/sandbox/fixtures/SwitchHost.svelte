<script>
  // Grader fixture: the shared switch driven by a parent that owns the state (or refuses changes).
  import { Switch } from '@airball/ui-kit';
  const mode = window.__props?.mode || 'owned';
  let on = $state(false);
  const calls = [];
  window.__mb = { calls };
</script>

<div class="mb-stage">
  <button type="button" data-testid="before">before</button>
  <Switch checked={on} label="Auto" name="opt_in" data-testid="sw"
    onchange={(next) => { calls.push(next); if (mode !== 'refuse') on = next; }} />
  <Switch checked={true} label="Locked on" disabled={true} data-testid="dis-on" onchange={() => calls.push('disabled')} />
  <Switch checked={true} label="Open on" data-testid="ref-on" onchange={() => {}} />
  <Switch checked={false} label="Open off" data-testid="ref-off" onchange={() => {}} />
</div>

<style>
  .mb-stage { display: flex; gap: 24px; align-items: center; padding: 16px; }
</style>
