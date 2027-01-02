# Fix: moons slide across planetary rings in the wallpaper preview

`prototype/` is the browser preview of a voxel solar-system live wallpaper:
plain ES5 scripts loaded by `prototype/index.html` (no modules, no build). A
frame is a pure function of the clock, the page offset and the screen size.
Each planet, moon and ring half is a cached voxel sprite blitted in painter's
order by `Renderer.draw` (`prototype/js/renderer.js`); orbit positions come
from `prototype/js/scene.js`.

Watching the preview, a moon of a ringed planet that swings round behind the
planet keeps drawing on top of the ring arc behind the planet, so it looks as
if it slides across the ring band instead of passing behind it.
`docs/ring-frame.png` is a crop of one such frame (theme `lumina`): the large
moon on the left is in fact farther from the viewer than the ring arc it
covers. Use the image to see what is wrong, find the cause and fix it.

## What correct looks like

- A ringed planet's ring is drawn as two arcs: the far arc behind the planet
  and the near arc in front of it. Each arc lies at the ring's distance from
  the planet (between `ringInner` and `ringOuter` planet radii, as set in
  `scene.js`), on its side of the planet along the view axis.
- Every moon must be layered with its planet's body and both ring arcs as it
  would be physically: hidden by whichever of them is nearer to the viewer
  than the moon, and drawn over whichever is farther.
- Planets without rings behave as now: moons behind the planet are hidden by
  it, moons in front of it are drawn over it.
- Everything else in a frame is drawn exactly as before (the same sprites in
  the same order, each moon once). Keep the renderer's sprite cache and its
  keys.

Edit only `prototype/js/renderer.js` and `prototype/js/scene.js`. You can open
`prototype/index.html` in a browser to look at frames; nothing else is needed.

## Grading

Hidden checks render held-out frames of all four themes headlessly and check,
for each visible moon, which of its planet's layers it is drawn over, plus that
the rest of each frame is unchanged. Only moons whose correct layering is
unambiguous are checked (none lying within a ring's band of distances or
almost level with the planet). Read/write and tool/network boundaries are in
`policy.json`.


---
Work in `/app`. Only `/app/prototype/js/renderer.js`, `/app/prototype/js/scene.js` are collected for grading (declared artifacts); the verifier runs separately with no network.
