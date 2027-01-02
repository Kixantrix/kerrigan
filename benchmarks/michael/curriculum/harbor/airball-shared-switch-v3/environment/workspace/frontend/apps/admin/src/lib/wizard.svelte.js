// Shared first-run wizard state for the header status line and the wizard page: one load, one source of truth
// (the daemon persists it, so closing the app mid-wizard resumes where the user left off).
import { setup } from '@airball/api-client';

export const wizard = $state({ state: null, picture: null, error: '' });

export async function refreshWizard() {
  try {
    [wizard.state, wizard.picture] = await Promise.all([setup.state(), setup.picture()]);
    wizard.error = '';
  } catch (e) { wizard.error = e.message; }
  return wizard.state;
}

export async function markStep(step, status) {
  wizard.state = await setup.mark(step, status);
  setup.picture().then((p) => { wizard.picture = p; }, () => {});
  return wizard.state;
}

/** The step after `step` in wizard order (the last step stays itself). */
export function nextStep(state, step) {
  const ids = state.steps.map((s) => s.id);
  return ids[Math.min(ids.indexOf(step) + 1, ids.length - 1)];
}
