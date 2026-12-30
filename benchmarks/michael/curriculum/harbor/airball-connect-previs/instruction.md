# Design: build the connect and approval previs screens from their screenshots

`specs/projects/airball-dvr/previs/` holds static HTML mockups ("previs") of
the Airball DVR apps, styled with shared design tokens (`tokens.css`) and a
small component kit (`kit.css`). A phone or TV connects to a PC on the home
network in four steps: find the PC, wait for the owner to approve (showing a
code), approved, or denied.

Build that flow as one page, `connect.html` with its styles in `connect.css`
(both are stubs and the only writable files), so that it reproduces the
screenshots in `img/`:

- `connect-1-find-360.jpg`, `connect-1-find-1280.jpg`: step 1 on a phone and
  a laptop;
- `connect-2-wait-360.jpg`, `connect-2-wait-1280.jpg`: step 2;
- `connect-3-ok-360.jpg`: step 3;
- `connect-4-denied-360.jpg`, `connect-4-denied-1920.jpg`: step 4;
- `connect-tv-wait-1920.jpg`: step 2 in the ten-foot (TV) profile.

Match what they show: the text, the layout at each width, and the colours.

How the page works:

- `previs.js` (read-only; keep its `<script>` at the end of the body) copies
  the query string onto the page: `?step=N` becomes `data-step="N"` on
  `<body>`, and `?tv=1` adds the class `ab-tv` to `<html>`. Show only the
  current step's content (1 to 4); `?tv=1` shows the same step in the TV
  profile.
- It also draws icons: `<i data-i="name"></i>` becomes an inline SVG icon;
  the names are the keys of `ICONS` in `previs.js`.
- Use the tokens (`var(--ab-…)`) and kit classes; the page background is
  `--ab-ink-0`. Keep the `<link>`s to `tokens.css` and `kit.css`.

Open `connect.html?step=1` (and `step=2`… `step=4`, `&tv=1`) in a browser to
compare with the screenshots. No network or build step is needed.

## Grading

Hidden checks open the page in a headless Chromium at the screenshots' sizes
for each step and the TV profile, read the visible text, and measure what the
screenshots show (positions, sizes, alignment and colours) with generous
tolerances, so any markup that reproduces the screens passes. Fonts may differ
from the screenshots. Read/write and tool/network boundaries are in
`policy.json`.


---
Work in `/app`. Only `/app/specs/projects/airball-dvr/previs/connect.css`, `/app/specs/projects/airball-dvr/previs/connect.html` are collected for grading (declared artifacts); the verifier runs separately with no network.
