// Load / edit / save of the daemon settings, shared by the Sources and Settings pages.
import { api } from '@airball/api-client';

export class SettingsForm {
  settings = $state(null);
  status = $state(null);
  message = $state('');
  failed = $state(false);
  dirty = $state(false);
  savedAt = $state(0);
  onsaved = null;

  // `scope` limits a save to some top-level settings keys, laid over the daemon's current settings, so a form that
  // has been open for a while cannot overwrite what another section on the page saved in the meantime.
  constructor(scope = null) { this.scope = scope; }

  say = (text, bad = false) => { this.message = text; this.failed = bad; };

  load = async () => {
    try {
      const [settings, status] = await Promise.all([api.settings(), api.status()]);
      this.status = status;
      this.settings = settings;
      this.dirty = false;
      this.onsaved?.();
    } catch (e) {
      this.say(`Could not load settings: ${e.message}`, true);
    }
  };

  save = async () => {
    try {
      let next = $state.snapshot(this.settings);
      if (this.scope) {
        const fresh = await api.settings();
        for (const key of this.scope) fresh[key] = next[key];
        next = fresh;
      }
      this.settings = await api.saveSettings(next);
      this.dirty = false;
      this.savedAt += 1;
      this.say('Settings saved.');
      this.onsaved?.();
    } catch (e) {
      this.say(e.message, true);
    }
  };

  touch = () => { this.dirty = true; };
}
