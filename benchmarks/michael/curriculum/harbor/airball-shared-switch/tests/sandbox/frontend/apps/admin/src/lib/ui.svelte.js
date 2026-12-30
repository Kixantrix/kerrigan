// Shell-level UI state shared by the logo menu, the header search button and the search palette.
import { focusSection } from './routes.js';

export const ui = $state({ searchOpen: false, appMenuOpen: false });

export const openSearch = () => { ui.appMenuOpen = false; ui.searchOpen = true; };
export const openAppMenu = () => { ui.searchOpen = false; ui.appMenuOpen = true; };

/** Jump to a search entry: a page (and section), or the App menu. */
export function goTo(entry) {
  ui.searchOpen = false;
  if (entry.page === 'app') { openAppMenu(); return; }
  const hash = `#/${entry.page}${entry.anchor ? `?focus=${entry.anchor}` : ''}`;
  if (location.hash === hash) focusSection(entry.anchor);
  else location.hash = hash;
}
