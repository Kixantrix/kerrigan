# Fix: one shared on/off switch for the admin app, matching the screenshots

The admin app (`frontend/apps/admin`, Svelte 5) draws its on/off switches three
different ways: the Picture quality "Auto" switch, the App menu's "Start with
this PC" switch and the Viewers page's two checkbox switches all look and
behave differently, and the user reports that the Auto button "still looks
weird". Replace them with one shared switch. The screenshots in
`docs/ui/screens/` show the intended result (1280 px wide):

- `auto-on-1280.png`, `auto-off-1280.png`: Picture quality with Auto on (no
  step calibrated yet) and off.
- `auto-focus-1280.png`: the Auto switch with keyboard focus.
- `switch-appmenu-1280.png`, `switch-viewers-1280.png`,
  `switch-permissions-1280.png`: the other three switches.

## The shared switch

`frontend/packages/ui-kit/src/components/Switch.svelte` (currently a stub),
exported from `frontend/packages/ui-kit/src/index.js` as `Switch`:

- Props `checked` (default `false`), `label` (its accessible name), `disabled`
  and `onchange(next)`. Any other props (for example `data-testid` or `name`)
  go on the switch element.
- A real `<button>` with `role="switch"` and `aria-checked`.
- The parent owns the value: a click calls `onchange` with the flipped value,
  and the switch always shows the `checked` it is given, never a value of its
  own.
- It looks like the switches in the screenshots, on and off, with keyboard
  focus (`auto-focus-1280.png`) and disabled (the Auto switch in
  `auto-on-1280.png`). The colours come from the app's design tokens
  (`frontend/packages/ui-kit/src/tokens.css`). A disabled switch ignores
  clicks.

## Where it is used

- **Picture quality** (`routes/PictureQuality.svelte`), the Auto switch (keep
  `data-testid="quality-auto"`, label `Auto`):
  - Beside it, a state line with `data-testid="auto-state"`, worded exactly
    as in the screenshots for on and for off.
  - With Auto on, the five-step scale is read-only (its step buttons are
    disabled). The step Auto is using is the checked one and shows the chip
    `Auto picked this`. Below the scale, a line with `data-testid="auto-why"`
    reads `Auto picked step N`, then `: ` and the selector's explanation when
    there is one, then ` It has stepped down for now to keep playback
    smooth.` when the current rung is set and is not `R0`.
  - With Auto off, the scale works as before (the chosen step is checked and
    shows `Selected`) and there is no `auto-why` line.
  - When the models are ready, Auto is on and no step is available yet, the
    Auto switch is disabled and the help text under it adds the sentence
    shown in `auto-on-1280.png`.
  - Turning Auto off still hands control to the step Auto was using, as now.
- **App menu** (`routes/AppMenu.svelte`): "Start with this PC" (keep
  `data-testid="login-switch"`); a click saves the flipped value as now.
- **Viewers** (`routes/Viewers.svelte`): "Allow other devices on this network
  to watch" (`name="viewer_enabled"`) and "Viewers can add to the recording
  queue" (`name="viewers_can_schedule"`), each labelled with that text and
  showing its state as in the screenshots (the first one's state word with
  `data-testid="viewer-switch-state"`). A click saves the flipped setting as
  now.

Edit only `Switch.svelte`, the ui-kit `index.js`, `PictureQuality.svelte`,
`AppMenu.svelte` and `Viewers.svelte`. Everything else is read-only context.
Only the packages the app already uses are available (Svelte 5 and the
workspace packages).

## Grading

Hidden checks compile the components with Svelte 5.60 and mount them in a
headless Chromium with held-out props and API responses. They check the
switch's semantics, its behaviour on click, focus and disabled, and its look
(read from rendered pixels, so any markup that draws the described track and
knob passes), the three screens' states and saved values, and that the
existing scale still works. Read/write and tool/network boundaries are in
`policy.json`.


---
Work in `/app`. Only `/app/frontend/apps/admin/src/routes/AppMenu.svelte`, `/app/frontend/apps/admin/src/routes/PictureQuality.svelte`, `/app/frontend/apps/admin/src/routes/Viewers.svelte`, `/app/frontend/packages/ui-kit/src/components/Switch.svelte`, `/app/frontend/packages/ui-kit/src/index.js` are collected for grading (declared artifacts); the verifier runs separately with no network.
