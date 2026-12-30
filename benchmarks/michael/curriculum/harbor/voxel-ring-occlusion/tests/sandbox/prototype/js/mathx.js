/*
 * Deterministic maths: integer hashing, xorshift RNG, 3D value noise and packed
 * colour helpers.
 *
 * Nothing in the renderer may use Math.random. Every value that looks random is
 * derived from a seed or a timestamp, because the whole scene has to be
 * reconstructible from scratch at any instant.
 */
(function (global) {
  'use strict';
  var V = global.Voxel = global.Voxel || {};

  // ------------------------------------------------------------------
  // Deterministic hashing / noise
  // ------------------------------------------------------------------

  function hashInt(n) {
    n = n | 0;
    n = (n ^ 61) ^ (n >>> 16);
    n = (n + (n << 3)) | 0;
    n = n ^ (n >>> 4);
    n = Math.imul(n, 0x27d4eb2d);
    n = n ^ (n >>> 15);
    return n >>> 0;
  }

  function hash3(a, b, c) {
    return hashInt(
      (Math.imul(a | 0, 73856093) ^ Math.imul(b | 0, 19349663) ^ Math.imul(c | 0, 83492791)) | 0
    );
  }

  function hash01(h) {
    return (h >>> 8) / 16777216;
  }

  function Rng(seed) {
    this.s = hashInt(seed) | 0;
    if (this.s === 0) this.s = 0x1a2b3c4d;
  }
  Rng.prototype.next = function () {
    var x = this.s;
    x ^= x << 13; x = x | 0;
    x ^= x >>> 17;
    x ^= x << 5; x = x | 0;
    this.s = x;
    return x >>> 0;
  };
  Rng.prototype.f = function () { return this.next() / 4294967296; };
  Rng.prototype.range = function (a, b) { return a + this.f() * (b - a); };
  Rng.prototype.int = function (n) { return this.next() % n; };

  function lerp(a, b, t) { return a + (b - a) * t; }
  function clamp(v, a, b) { return v < a ? a : (v > b ? b : v); }
  function clamp01(v) { return clamp(v, 0, 1); }
  function smoothstep(e0, e1, x) {
    var t = clamp01((x - e0) / (e1 - e0));
    return t * t * (3 - 2 * t);
  }

  // 3D value noise: trilinear interpolation of a hashed lattice.
  function valueNoise3(x, y, z, seed) {
    var xi = Math.floor(x), yi = Math.floor(y), zi = Math.floor(z);
    var xf = x - xi, yf = y - yi, zf = z - zi;
    var u = xf * xf * (3 - 2 * xf);
    var v = yf * yf * (3 - 2 * yf);
    var w = zf * zf * (3 - 2 * zf);
    function g(i, j, k) { return hash01(hashInt(hash3(i, j, k) ^ seed)); }
    var c000 = g(xi, yi, zi), c100 = g(xi + 1, yi, zi);
    var c010 = g(xi, yi + 1, zi), c110 = g(xi + 1, yi + 1, zi);
    var c001 = g(xi, yi, zi + 1), c101 = g(xi + 1, yi, zi + 1);
    var c011 = g(xi, yi + 1, zi + 1), c111 = g(xi + 1, yi + 1, zi + 1);
    var x00 = lerp(c000, c100, u), x10 = lerp(c010, c110, u);
    var x01 = lerp(c001, c101, u), x11 = lerp(c011, c111, u);
    return lerp(lerp(x00, x10, v), lerp(x01, x11, v), w);
  }

  function fbm3(x, y, z, seed, octaves) {
    var sum = 0, amp = 0.5, norm = 0, f = 1;
    for (var i = 0; i < octaves; i++) {
      sum += amp * valueNoise3(x * f, y * f, z * f, seed + i * 1013);
      norm += amp;
      amp *= 0.5;
      f *= 2.03;
    }
    return sum / norm;
  }

  // ------------------------------------------------------------------
  // Colour helpers (packed 0xRRGGBB)
  // ------------------------------------------------------------------

  function rgb(r, g, b) {
    return ((clamp(r | 0, 0, 255) << 16) | (clamp(g | 0, 0, 255) << 8) | clamp(b | 0, 0, 255)) >>> 0;
  }
  function cr(c) { return (c >> 16) & 255; }
  function cg(c) { return (c >> 8) & 255; }
  function cb(c) { return c & 255; }
  function mix(c1, c2, t) {
    return rgb(
      cr(c1) + (cr(c2) - cr(c1)) * t,
      cg(c1) + (cg(c2) - cg(c1)) * t,
      cb(c1) + (cb(c2) - cb(c1)) * t
    );
  }
  function css(c, a) {
    return 'rgba(' + cr(c) + ',' + cg(c) + ',' + cb(c) + ',' + (a === undefined ? 1 : a) + ')';
  }


  
V.hashInt = hashInt; V.hash3 = hash3; V.hash01 = hash01; V.Rng = Rng;
  V.lerp = lerp; V.clamp = clamp; V.clamp01 = clamp01; V.smoothstep = smoothstep;
  V.valueNoise3 = valueNoise3; V.fbm3 = fbm3;
  V.rgb = rgb; V.cr = cr; V.cg = cg; V.cb = cb; V.mix = mix; V.css = css;
})(typeof window !== 'undefined' ? window : this);
