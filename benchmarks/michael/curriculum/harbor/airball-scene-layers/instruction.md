# Implement: the scene-layer planner for the viewer player

The viewer app plays one channel as its main picture. A host can compose a
scene of extra layers over it (picture-in-picture feeds, a split, a sponsor
stream). The player asks the host for `GET /v1/scene/layers` and must turn the
answer into a plan of what to draw. Write that planner as a pure ES module in
`frontend/apps/viewer/src/lib/layers.js` (currently a stub; the only writable
file). It never touches the DOM or the network. Plain JavaScript, Node 24 and
browser compatible, no imports.

The answer looks like
`{ "audio_owner": "<layer id>" | null, "layers": [<layer>, ...] }`, where a
layer is `{ id, order, visible, label, source, resolved_channel, rect, audio }`:
`source` is `{ kind: "channel", channel }` or `{ kind: "url_stream", url }`,
`rect` is `{ x, y, w, h }` in percent of the player frame, and `audio` is
`{ level, owner }`. Any field may be missing or malformed.

## Exports

- `MAX_LAYERS = 8`.
- `FULL`: the frozen object `{ x: 0, y: 0, w: 100, h: 100 }`.
- `NO_LAYERS`: the frozen object
  `{ active: false, main: null, extras: [], note: "", mainAudible: true }`.
- `decodeBudget({ cores, tv = false, native = false } = {})`: how many videos
  this device may decode at once, the main picture included. `cores` defaults
  to `globalThis.navigator?.hardwareConcurrency`, or 4 when that is missing.
  `native` gives 1; otherwise `tv` gives 2; otherwise 4 when `cores >= 8`, 3
  when `cores >= 4`, else 2.
- `layerStreamUrl(layer, channel)`: the stream a layer may load, or `""`.
  - Channel source: the channel id is `layer.resolved_channel`, else
    `source.channel`, else the `channel` argument (the first non-empty one).
    It is valid only if it matches `^[A-Za-z0-9][A-Za-z0-9._-]{0,39}$`; then
    the stream is `/v1/hls/raw/<id>/live.m3u8` (id URI-component encoded).
  - URL source: `source.url` must be a string that parses as a URL (WHATWG
    `URL`) with protocol `https:` and no username or password. Its host,
    lower-cased and without a trailing dot, must not be, or be a subdomain of,
    any of: `netflix.com`, `nflxvideo.net`, `disneyplus.com`,
    `disney-plus.net`, `hulu.com`, `primevideo.com`, `amazonvideo.com`,
    `max.com`, `hbomax.com`, `peacocktv.com`, `paramountplus.com`,
    `tv.apple.com`, `espn.com`, `foxsports.com`, `nfl.com`, `sling.com`,
    `fubo.tv`. Its path plus `?` plus query (`pathname + "?" + search`; not the
    fragment) must not contain, case-insensitively, any of `widevine`,
    `playready`, `fairplay`, `drm`, `license`, `licence`, `encrypted`, `ckc`.
    Then the stream is the parsed URL's `href`.
  - Anything else (other kinds, missing source or layer) gives `""`.
- `planLayers(payload, { channel = "", budget = decodeBudget() } = {})`:
  1. Only the first `MAX_LAYERS` entries of `payload.layers` (in payload order)
     are considered. If `layers` is not a non-empty array, return `NO_LAYERS`.
  2. Each entry's order is its `order` if that is a finite number, else its
     index in the array. Entries are sorted by order, ties keeping payload
     order.
  3. The main layer is the first sorted entry with id `main` whose source is a
     channel source resolving (as above, without validation) to `channel`;
     else the first sorted entry with such a source. `main` is
     `{ id, rect, order, level }` for it (`level`: its finite `audio.level`,
     else 1), or `{ id: "main", rect: FULL, order: -1, level: 1 }` if none.
  4. Every other entry with a truthy `visible` is wanted if
     `layerStreamUrl(entry, channel)` is non-empty (otherwise it is blocked),
     as `{ id, url, kind, rect, order, owner, level, label }`: `kind` is
     `source.kind`, `owner` is whether its id equals `payload.audio_owner`,
     `level` is its finite `audio.level` clamped to [0, 1] (else 0), and
     `label` is its `label` or `""`.
  5. A rect is built from `{ x, y, w, h }` with defaults 0, 0, 100, 100 for
     values that are not finite numbers; then `x` and `y` are clamped to
     [0, 100], then `w = min(100 - x, max(1, w))` and
     `h = min(100 - y, max(1, h))`.
  6. Budget: the main picture always takes one decode, so `max(0, budget - 1)`
     wanted entries are kept: the audio owner first, then larger area
     (`w * h`), then lower order. `extras` are the kept entries in sorted
     (back-to-front) order.
  7. `note`: when entries are wanted but none is kept, `This device can show
     only the main picture, so the extra layers are hidden.`; else when some
     are dropped, `This device can show only some of the extra layers at
     once.`; else when any entry was blocked, `A layer was skipped because its
     source is not allowed.`; else `""`.
  8. Return `{ active: true, main, extras, note, mainAudible }`, where
     `mainAudible` is false exactly when a kept extra is the audio owner.

## Grading

Hidden checks import the module and call it with held-out inputs, comparing
the returned values exactly. Read/write and tool/network boundaries are in
`policy.json`.


---
Work in `/app`. Only `/app/frontend/apps/viewer/src/lib/layers.js` is collected for grading (declared artifact); the verifier runs separately with no network.
