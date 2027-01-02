# Fix: ringed planets render wrongly in the wallpaper preview

`prototype/` is the browser preview of a voxel solar-system live wallpaper:
plain ES5 scripts loaded by `prototype/index.html` (no modules, no build). A
frame is a pure function of the clock, the page offset and the screen size.
Each body and ring half is a cached voxel sprite blitted by `Renderer.draw`
(`prototype/js/renderer.js`); positions come from `prototype/js/scene.js`.

The user says ringed planets look wrong as they animate. `docs/ring-frames.png`
shows four frames of one ringed planet from the preview (theme `lumina`,
times relative to the first frame). Work out from the frames what is rendered
wrongly, find the cause and fix it so every frame renders correctly.

Change nothing else about a frame: the same sprites are drawn, each once, and
the renderer's sprite cache and its keys stay as they are. Edit only
`prototype/js/renderer.js` and `prototype/js/scene.js`. You can open
`prototype/index.html` in a browser to look at frames.

## Grading

Hidden checks render held-out frames of all four themes headlessly and judge
the corrected behaviour where the correct result is unambiguous, plus that the
rest of each frame is unchanged. Read/write and tool/network boundaries are in
`policy.json`.


---
Work in `/app`. Only `/app/prototype/js/renderer.js`, `/app/prototype/js/scene.js` are collected for grading (declared artifacts); the verifier runs separately with no network.
