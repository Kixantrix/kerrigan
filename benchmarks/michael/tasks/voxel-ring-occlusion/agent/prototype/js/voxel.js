/*
 * Voxel sphere rasterisation. A sphere is shaded into an N x N grid of voxel
 * faces, then expanded with a subtle bevel so each cell reads as a cube.
 */
(function (global) {
  'use strict';
  var V = global.Voxel = global.Voxel || {};
  var mix = V.mix, cr = V.cr, cg = V.cg, cb = V.cb;
  var clamp01 = V.clamp01, fbm3 = V.fbm3, hash3 = V.hash3, hash01 = V.hash01;

  // ------------------------------------------------------------------
  // Voxel sphere rasterisation
  // ------------------------------------------------------------------
  //
  // A sphere is shaded into an N x N grid where each cell is one voxel face,
  // then expanded by an integer factor with a bevel so each cell reads as a
  // cube rather than a fat pixel. The result is cached; at draw time a planet
  // costs one bitmap blit.

  var LIGHT = [-0.62, -0.34, 0.71]; // sun is to the left and slightly up

  function normalize3(v) {
    var m = Math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]);
    return [v[0] / m, v[1] / m, v[2] / m];
  }

  function shadeSphere(n, opt) {
    var out = new Uint8ClampedArray(n * n * 4);
    var L = normalize3(opt.light || LIGHT);
    var pal = opt.surfaces;
    var seed = opt.seed | 0;
    var bandScale = opt.bandScale || 2.4;
    var atmo = opt.atmo;
    var emissive = !!opt.emissive;

    /*
     * Axial rotation is applied to the *sampling* of the surface, not to the
     * geometry: the sphere and its lighting are unchanged, and only the terrain
     * spins underneath. That means a rotation frame costs exactly the same as
     * the base sprite and needs no extra machinery.
     */
    var spin = opt.spin || 0;
    var cs = Math.cos(spin), sn = Math.sin(spin);

    for (var j = 0; j < n; j++) {
      for (var i = 0; i < n; i++) {
        var u = ((i + 0.5) / n) * 2 - 1;
        var v = ((j + 0.5) / n) * 2 - 1;
        var r2 = u * u + v * v;
        var o = (j * n + i) * 4;
        if (r2 > 1) { out[o + 3] = 0; continue; }

        var nz = Math.sqrt(1 - r2);
        var nx = u, ny = v;

        // Surface coordinates, rotated about the vertical axis.
        var tx = nx * cs + nz * sn;
        var tz = -nx * sn + nz * cs;

        // Terrain: low-frequency bands with a quantised blend so we get flat
        // patches rather than a smooth gradient.
        var t = fbm3(tx * bandScale, ny * bandScale * 1.75, tz * bandScale, seed, 3);
        t = clamp01((t - 0.5) * 1.55 + 0.5);
        var fi = t * (pal.length - 1);
        var i0 = Math.floor(fi);
        var i1 = Math.min(i0 + 1, pal.length - 1);
        // Snap to a palette entry rather than blending. Flat terraces are what
        // make the surface read as carved blocks instead of an airbrush.
        var base = (fi - i0) < 0.5 ? pal[i0] : pal[i1];

        var shade;
        if (emissive) {
          shade = 0.72 + 0.5 * nz;
        } else {
          var d = nx * L[0] + ny * L[1] + nz * L[2];
          // Wrapped ("half") lambert. A hard terminator makes the unlit half
          // disappear against a black field and the planet reads as a bitten
          // circle; wrapping keeps the whole silhouette legible while still
          // giving a clear light direction.
          var lit = Math.pow(clamp01(d * 0.5 + 0.5), 1.75);
          shade = 0.14 + 0.95 * lit;
          // Rim light on the sunward limb reads as atmosphere.
          var rim = Math.pow(1 - nz, 3.2) * Math.max(0, d);
          if (rim > 0) base = mix(base, atmo, clamp01(rim * 1.15));
          // Night-side settlements. Keyed to surface coordinates so they turn
          // with the planet instead of sitting still on the screen.
          if (opt.cityLight && lit < 0.10) {
            var hcity = hash3(
              Math.round(tx * 24), Math.round(ny * 24), Math.round(tz * 24) ^ (seed ^ 0x5eed)
            );
            if (hash01(hcity) > 0.94) {
              base = opt.cityLight;
              shade = 0.5 + 0.35 * hash01(hcity >>> 3);
            }
          }
        }

        // Per-voxel material jitter stops flat regions looking like vector art.
        // Deliberately keyed to the voxel grid rather than the surface, so it
        // reads as material grain and keeps the block edges crisp.
        shade *= 0.945 + 0.11 * hash01(hash3(i, j, seed ^ 0x77));

        out[o] = cr(base) * shade;
        out[o + 1] = cg(base) * shade;
        out[o + 2] = cb(base) * shade;
        out[o + 3] = 255;
      }
    }
    return { data: out, size: n };
  }

  /*
   * Expand an n x n voxel grid by integer factor k, adding a very slight bevel
   * so each cell reads as a cube face. The bevel has to stay subtle: push it
   * and the planet turns into a waffle grid instead of a carved sphere.
   */
  function bevelExpand(src, k) {
    var n = src.size;
    var m = n * k;
    var out = new Uint8ClampedArray(m * m * 4);
    var s = src.data;
    var edge = k >= 3 ? 1 : 0;
    for (var j = 0; j < n; j++) {
      for (var i = 0; i < n; i++) {
        var so = (j * n + i) * 4;
        if (s[so + 3] === 0) continue;
        var r = s[so], g = s[so + 1], b = s[so + 2];
        for (var dy = 0; dy < k; dy++) {
          for (var dx = 0; dx < k; dx++) {
            var f = 1.0;
            if (edge) {
              if (dy < edge && dx < edge) f = 1.05;
              else if (dy >= k - edge || dx >= k - edge) f = 0.93;
            }
            var oo = ((j * k + dy) * m + (i * k + dx)) * 4;
            out[oo] = r * f;
            out[oo + 1] = g * f;
            out[oo + 2] = b * f;
            out[oo + 3] = 255;
          }
        }
      }
    }
    return { data: out, size: m };
  }


  
V.shadeSphere = shadeSphere; V.bevelExpand = bevelExpand; V.LIGHT = LIGHT;
})(typeof window !== 'undefined' ? window : this);
