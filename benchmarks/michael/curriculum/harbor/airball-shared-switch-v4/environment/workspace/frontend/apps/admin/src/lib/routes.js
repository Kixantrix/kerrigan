// Admin navigation and the settings index. There is no Settings page: every setting lives with its feature and the
// global search (Ctrl K) jumps to it. `anchor` is the id of the section heading on the destination page.
export const routes = [
  { id: 'home', label: 'Home', icon: 'home' },
  { id: 'recordings', label: 'Recordings', icon: 'rec' },
  { id: 'channels', label: 'Channels', icon: 'antenna' },
  { id: 'scenes', label: 'Scenes', icon: 'scene' },
  { id: 'models', label: 'Models', icon: 'chip' },
  { id: 'viewers', label: 'Viewers', icon: 'user' },
  { id: 'diagnostics', label: 'Diagnostics', icon: 'shield' },
];

// Old bookmarks, the tray's "Open settings" and the setup wizard still use the previous page names.
export const aliases = { sources: 'channels', recording: 'recordings', settings: 'home' };

export const setupRoute = { id: 'setup', label: 'Set up Airball DVR' };

/** Parse `#/page?focus=anchor` into the route, the section to focus and whether the old Settings link was used. */
export function parseHash(hash) {
  const [name, query = ''] = hash.replace(/^#\/?/, '').split('?');
  const focus = new URLSearchParams(query).get('focus') || '';
  if (name === 'setup') return { route: setupRoute, focus, legacySettings: false };
  const id = aliases[name] || name;
  return { route: routes.find((r) => r.id === id) || routes[0], focus, legacySettings: name === 'settings' };
}

const rec = 'recordings';
export const settingsIndex = [
  // Recordings
  { label: 'Rewind window (how far back you can rewind)', keywords: 'buffer depth minutes pause rewind live retention time-shift size cap', page: rec, anchor: 'h-buffer', where: 'Storage and recording options' },
  { label: 'Rewind folder', keywords: 'rewind buffer drive storage location path live', page: rec, anchor: 'h-storage', where: 'Storage and recording options' },
  { label: 'Recordings folder', keywords: 'storage where save library path drive', page: rec, anchor: 'h-where', where: 'Storage and recording options' },
  { label: 'Storage size cap', keywords: 'space limit gb disk percent usage', page: rec, anchor: 'h-where', where: 'Storage and recording options' },
  { label: 'When the cap is reached', keywords: 'disk full delete oldest stop warn retention', page: rec, anchor: 'h-full', where: 'Storage and recording options' },
  { label: 'Recording padding, overrun and tuners', keywords: 'padding before after early late overrun tuner count conflicts', page: rec, anchor: 'h-times', where: 'Storage and recording options' },
  { label: 'Keep everything from favorite channels', keywords: 'keep favorites record all projected disk use', page: rec, anchor: 'h-times', where: 'Storage and recording options' },
  { label: 'Scheduled recordings', keywords: 'queue schedule add record game conflict', page: rec, anchor: 'h-queue', where: 'Scheduled recordings' },
  { label: 'Saved recordings', keywords: 'library delete keep lock pin', page: rec, anchor: 'h-lib', where: 'Saved recordings' },
  { label: 'TV guide source and refresh', keywords: 'guide epg listings schedule categories refresh', page: rec, anchor: 'h-guide', where: 'Storage and recording options' },
  // Channels
  { label: 'Tuner discovery', keywords: 'tuner hdhomerun address scan find device rescan signal', page: 'channels', anchor: 'h-tuner', where: 'Tuner' },
  { label: 'Favorite channels and priority', keywords: 'channels favorite star order priority sports hd search clash backup rewind lineup', page: 'channels', anchor: 'h-channels', where: 'Favorites and channels' },
  { label: 'Channels kept in the live buffer', keywords: 'recorder games enable buffer rewind tuned label id', page: 'channels', anchor: 'h-recorders', where: 'Advanced: live buffer channels' },
  // Scenes
  { label: 'Scenes', keywords: 'layout picture in picture split switch on air', page: 'scenes', anchor: '', where: 'Scenes' },
  { label: 'Edit scene (layout, source, ads policy)', keywords: 'scene layout secondary pip ads overlay skip', page: 'scenes', anchor: 'h-scene', where: 'Edit scene' },
  { label: 'Ad detections', keywords: 'ad break skip overlay commercials detector', page: 'scenes', anchor: 'h-detections', where: 'Ad detections' },
  // Models
  { label: 'Picture quality (steps 1 to 5, Auto)', keywords: 'vsr upscaler enhance quality model rung speed sharper fastest best balanced step slider', page: 'models', anchor: 'h-vsr', where: 'Picture quality' },
  { label: 'Calibration', keywords: 'gpu benchmark speed capacity measure heated deep re-calibrate later', page: 'models', anchor: 'h-cal', where: 'Picture quality' },
  { label: 'Model downloads', keywords: 'install verify checksum offline provisioning retry unavailable', page: 'models', anchor: 'h-vsr', where: 'Picture quality' },
  { label: 'Ad detection', keywords: 'ads detector commercials skip overlay experimental', page: 'models', anchor: 'h-ads', where: 'Ad detection' },
  { label: 'Video backend, fallback and target size', keywords: 'encoder shader tensorrt neural baseline width height resolution', page: 'models', anchor: 'h-encoder', where: 'Advanced' },
  { label: 'All models, hashes and pinning', keywords: 'engineering names sha256 qualification pin diagnostics ladder remove install', page: 'models', anchor: 'h-models-all', where: 'Advanced' },
  // Viewers
  { label: 'Allow other devices to watch', keywords: 'viewer access lan listener enable url qr link firewall address interface', page: 'viewers', anchor: 'h-access', where: 'Watch on another device' },
  { label: 'Viewer link and QR code', keywords: 'url copy phone tv open share scan', page: 'viewers', anchor: 'h-access', where: 'Watch on another device' },
  { label: 'Approved devices, roles and who is controlling', keywords: 'devices rename revoke approve pending watching role controller viewer block priority', page: 'viewers', anchor: 'h-devices', where: 'Devices' },
  { label: 'Viewers can add to the recording queue', keywords: 'schedule queue viewers permission record add controller', page: 'viewers', anchor: 'h-schedule', where: 'What viewers may do' },
  { label: 'Viewer port and stream network (address, bitrate, segments)', keywords: 'network bind host port bitrate mbps segment length transport', page: 'viewers', anchor: 'h-network', where: 'Advanced' },
  // App menu (logo)
  { label: 'Start with this PC', keywords: 'login startup autostart boot tray', page: 'app', anchor: '', where: 'App menu' },
  { label: 'Keep the PC awake while recording', keywords: 'sleep power awake', page: 'app', anchor: '', where: 'App menu' },
  { label: 'Updates', keywords: 'update upgrade version install about', page: 'app', anchor: '', where: 'App menu' },
  // Other
  { label: 'First-run setup', keywords: 'wizard setup again guide', page: 'setup', anchor: '', where: 'Set up Airball DVR' },
  { label: 'Required programs, hardware and storage health', keywords: 'diagnostics check ffmpeg ccextractor gpu problems logs', page: 'diagnostics', anchor: '', where: 'Diagnostics' },
];

const pageLabel = (page) => (page === 'app' ? 'App menu' : page === 'setup' ? 'Setup' : routes.find((r) => r.id === page)?.label || page);
const pageIcon = (page) => (page === 'app' ? 'gear' : page === 'setup' ? 'sliders' : routes.find((r) => r.id === page)?.icon || 'sliders');

/** Every setting plus the seven pages, as search results. */
export const searchEntries = [
  ...routes.map((r) => ({ label: r.label, keywords: 'page go to open', page: r.id, anchor: '', where: 'Page', icon: r.icon })),
  ...settingsIndex.map((s) => ({ ...s, icon: pageIcon(s.page), pageLabel: pageLabel(s.page) })),
];

/** Rank entries: all words must appear; label starts and label hits beat keyword hits. Empty query lists the pages. */
export function search(query, entries = searchEntries) {
  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  if (!words.length) return entries.filter((e) => e.where === 'Page');
  const scored = [];
  for (const e of entries) {
    const label = e.label.toLowerCase();
    const rest = `${e.keywords} ${e.where} ${pageLabel(e.page)}`.toLowerCase();
    let score = 0;
    let ok = true;
    for (const w of words) {
      if (label.startsWith(w)) score += 4;
      else if (label.split(/\W+/).some((t) => t.startsWith(w))) score += 3;
      else if (label.includes(w)) score += 2;
      else if (rest.split(/\W+/).some((t) => t.startsWith(w))) score += 1;
      else if (rest.includes(w)) score += 0.5;
      else { ok = false; break; }
    }
    if (ok) scored.push([score, e]);
  }
  return scored.sort((a, b) => b[0] - a[0]).map((s) => s[1]);
}

/** Scroll to a section heading once its page has rendered (pages load their data asynchronously). */
export function focusSection(anchor) {
  if (!anchor) return;
  let tries = 0;
  const timer = setInterval(() => {
    const el = document.getElementById(anchor);
    if (el || ++tries > 40) clearInterval(timer);
    if (!el) return;
    el.closest('details')?.setAttribute('open', ''); // a section inside a collapsed panel opens it
    el.scrollIntoView({ block: 'start' });
    el.setAttribute('tabindex', '-1');
    el.focus({ preventScroll: true });
    const card = el.closest('section, .card') || el;
    card.classList.add('hit');
    setTimeout(() => card.classList.remove('hit'), 1800);
  }, 100);
}
