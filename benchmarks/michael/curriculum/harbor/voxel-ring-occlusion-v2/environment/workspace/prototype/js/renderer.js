/*
 * The frame. Every body is a cached sprite, so drawing is a few dozen blits
 * plus a few hundred small rects.
 */
(function (global) {
  'use strict';
  var V = global.Voxel = global.Voxel || {};
  var mix = V.mix, css = V.css, lerp = V.lerp, clamp = V.clamp, clamp01 = V.clamp01;
  var shadeSphere = V.shadeSphere, bevelExpand = V.bevelExpand, hueRamp = V.hueRamp;
  var Camera = V.Camera, openFromAspect = V.openFromAspect;
  var SPIN_STEP = V.SPIN_STEP, LIGHT = V.LIGHT, smoothstep = V.smoothstep;
  var activeEvent = V.activeEvent, Rng = V.Rng, hashInt = V.hashInt;

  // ------------------------------------------------------------------
  // Renderer
  // ------------------------------------------------------------------

  function makeCanvas(w, h) {
    if (typeof OffscreenCanvas !== 'undefined') return new OffscreenCanvas(w, h);
    var c = document.createElement('canvas');
    c.width = w; c.height = h;
    return c;
  }

  function Renderer(scene) {
    this.scene = scene;
    this.cache = {};
    // The launcher's home-screen page count, or 0 if not yet known. It is what
    // lets each page frame a specific composition rather than an arbitrary
    // point along a polyline.
    this.pageCount = 0;
  }

  /*
   * Sprites are cached by key. The number of distinct sprites is fixed by the
   * scene, so this is a one-time cost at surface creation. On the device this
   * becomes a small map of Bitmaps.
   */
  Renderer.prototype.sprite = function (key, n, k, opt) {
    var hit = this.cache[key];
    if (hit) return hit;
    var expanded = bevelExpand(shadeSphere(n, opt), k);
    var cv = makeCanvas(expanded.size, expanded.size);
    var cx = cv.getContext('2d');
    var img = cx.createImageData(expanded.size, expanded.size);
    img.data.set(expanded.data);
    cx.putImageData(img, 0, 0);
    this.cache[key] = cv;
    return cv;
  };

  // Constant voxel size in world space, so everything in the system is built
  // from the same size blocks. Kept deliberately coarse: around 14-20 voxels
  // across a planet is what reads as "voxel" rather than "textured sphere".
  function voxelRes(worldRadius) {
    return clamp(Math.round(worldRadius * 0.165), 8, 22);
  }

  function drawSprite(ctx, sp, cx, cy, r) {
    var d = r * 2;
    if (d < 1) return;
    // Nearest-neighbour keeps voxel edges crisp when magnifying, which is the
    // whole visual identity. Only smooth when minifying, where crisp edges
    // just turn into aliasing.
    ctx.imageSmoothingEnabled = d < sp.width;
    ctx.drawImage(sp, cx - r, cy - r, d, d);
    ctx.imageSmoothingEnabled = true;
  }

  /*
   * Quantised axial rotation. Each distinct frame is a separately cached
   * sprite, so the step size is a direct memory/smoothness trade. Because the
   * spin is bounded by one sweep of the home screen, the number of frames a
   * body can ever occupy is bounded too.
   */
  function spinFrame(cam, rate) {
    return Math.round(cam.spin * rate / SPIN_STEP);
  }

  Renderer.prototype.draw = function (ctx, w, h, offset, timeMs, openAmount) {
    var scene = this.scene, th = scene.theme;
    var open = (openAmount === undefined) ? openFromAspect(w, h) : openAmount;
    var cam = new Camera(w, h, offset, this.pageCount, open, scene, timeMs);
    var ev = activeEvent(th, timeMs);
    var i;

    ctx.save();
    ctx.fillStyle = '#000000';
    ctx.fillRect(0, 0, w, h);

    // A barely-there band keeps the frame from reading as a flat void while
    // leaving the vast majority of pixels at true black for the OLED.
    var g = ctx.createLinearGradient(0, 0, 0, h);
    g.addColorStop(0, css(th.sunGlow, 0));
    g.addColorStop(clamp01(cam.cy / h), css(th.sunGlow, 0.05 * cam.ambient));
    g.addColorStop(1, css(th.sunGlow, 0));
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, w, h);

    this.drawStars(ctx, cam, timeMs);
    this.drawBelt(ctx, cam, timeMs);

    // Painter's algorithm across the orbital plane: far-side planets, then the
    // star, then near-side planets.
    var back = [], front = [];
    for (i = 0; i < scene.planets.length; i++) {
      var p = scene.planets[i];
      var pos = scene.planetPos(p, timeMs, cam.proj);
      (pos.front ? front : back).push({ p: p, pos: pos });
    }
    var byDepth = function (a, b) { return a.pos.y - b.pos.y; };
    back.sort(byDepth); front.sort(byDepth);

    for (i = 0; i < back.length; i++) this.drawPlanet(ctx, cam, back[i].p, back[i].pos, timeMs);
    this.drawSun(ctx, cam, ev);
    for (i = 0; i < front.length; i++) this.drawPlanet(ctx, cam, front[i].p, front[i].pos, timeMs);

    this.drawMotes(ctx, cam);
    if (ev) this.drawEvent(ctx, cam, ev, w, h);

    ctx.restore();
  };

  Renderer.prototype.drawStars = function (ctx, cam, timeMs) {
    var stars = this.scene.stars;
    // One star twinkles at a time, on a slow deterministic rotation.
    var twinkleIdx = Math.floor(timeMs / 4000) % stars.length;
    var twinklePhase = (timeMs % 4000) / 4000;
    for (var i = 0; i < stars.length; i++) {
      var s = stars[i];
      // The sky is drawn at its own fixed scale, so density and star size stay
      // constant whether we are zoomed into one world or looking at all of them.
      var x = cam.skyX(s.x, s.depth);
      var y = cam.skyY(s.y, s.depth);
      if (x < -8 || y < -8 || x > cam.w + 8 || y > cam.h + 8) continue;
      var a = s.alpha;
      var sz = s.size;
      if (i === twinkleIdx) {
        var boost = Math.sin(twinklePhase * Math.PI);
        a = clamp01(a + boost * 0.4);
        sz += boost * 1.1;
      }
      ctx.fillStyle = css(s.color, a);
      ctx.fillRect(x - sz / 2, y - sz / 2, sz, sz);
      if (s.glint) {
        ctx.fillStyle = css(s.color, a * 0.30);
        ctx.fillRect(x - sz * 1.9, y - sz * 0.16, sz * 3.8, sz * 0.32);
        ctx.fillRect(x - sz * 0.16, y - sz * 1.9, sz * 0.32, sz * 3.8);
      }
    }
  };

  Renderer.prototype.drawBelt = function (ctx, cam, timeMs) {
    var th = this.scene.theme, belt = this.scene.belt;
    var flatColor = css(mix(0x0c0c10, th.beltColor, 0.8), 0.6);
    for (var i = 0; i < belt.length; i++) {
      var b = belt[i];
      var pos = this.scene.orbitPos(
        b.orbit, b.vOrbit, b.periodMs, b.phase, timeMs, cam.proj, b.planeTilt, b.planeSquash
      );
      var x = cam.sx(pos.x, 1), y = cam.sy(pos.y, 1);
      var sz = b.size * cam.scale;
      if (x < -sz - 2 || y < -sz - 2 || x > cam.w + sz + 2 || y > cam.h + sz + 2) continue;
      if (sz < 3) {
        // Below a few pixels a sprite is indistinguishable from a dot and
        // costs a blit, so draw the cheap thing.
        ctx.fillStyle = flatColor;
        var d = Math.max(1, sz);
        ctx.fillRect(x - d / 2, y - d / 2, d, d);
        continue;
      }
      // Four shared rock sprites is enough variety to hide the repetition at
      // belt scale, and keeps the cache tiny.
      var sp = this.sprite('rock' + b.variant, 6, 4, {
        surfaces: hueRamp(mix(th.beltColor, 0x9a9aa4, 0.35), th.coolTint, th.sunCore),
        seed: 7717 + b.variant * 131,
        bandScale: 2.2,
        atmo: th.beltColor
      });
      ctx.globalAlpha = 0.55 + b.shade * 0.3;
      drawSprite(ctx, sp, x, y, sz / 2);
      ctx.globalAlpha = 1;
    }
  };

  Renderer.prototype.drawSun = function (ctx, cam, ev) {
    var th = this.scene.theme;
    var r = this.scene.sunRadius * cam.scale;
    var x = cam.sx(0, 1), y = cam.sy(0, 1);
    var flare = (ev && ev.kind === 'flare') ? Math.sin(ev.progress * Math.PI) * 0.5 : 0;
    var halo = r * (5.5 + flare * 2);
    if (x < -halo || x > cam.w + halo) return;

    // Additive blending is what separates "a star" from "an orange circle".
    // Everything under the halo brightens toward the core colour instead of
    // being tinted by a translucent overlay.
    ctx.globalCompositeOperation = 'lighter';
    var g = ctx.createRadialGradient(x, y, r * 0.4, x, y, halo);
    g.addColorStop(0, css(th.sunMid, (0.40 + flare * 0.25) * cam.ambient));
    g.addColorStop(0.16, css(th.sunGlow, (0.17 + flare * 0.10) * cam.ambient));
    g.addColorStop(1, css(th.sunGlow, 0));
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(x, y, halo, 0, Math.PI * 2);
    ctx.fill();
    ctx.globalCompositeOperation = 'source-over';

    var sp = this.sprite('sun', voxelRes(this.scene.sunRadius), 4, {
      surfaces: [
        mix(th.sunMid, th.sunGlow, 0.35),
        th.sunMid,
        mix(th.sunCore, th.sunMid, 0.45),
        th.sunCore,
        mix(th.sunCore, 0xffffff, 0.5)
      ],
      seed: 1337,
      bandScale: 2.0,
      emissive: true,
      atmo: th.sunCore
    });
    drawSprite(ctx, sp, x, y, r * (1 + flare * 0.06));

    // A tight additive core burns out the centre so the surface detail reads
    // as texture inside light rather than as a pixelated ball. Pulled back at
    // cover zoom: up close the star is the single brightest thing in the
    // wallpaper, and the whole point is a dark screen.
    ctx.globalCompositeOperation = 'lighter';
    var coreAmb = lerp(0.55, 1, cam.open);
    var cg = ctx.createRadialGradient(x, y, 0, x, y, r * 1.5);
    cg.addColorStop(0, css(th.sunCore, 0.42 * coreAmb));
    cg.addColorStop(0.55, css(th.sunMid, 0.16 * coreAmb));
    cg.addColorStop(1, css(th.sunMid, 0));
    ctx.fillStyle = cg;
    ctx.beginPath();
    ctx.arc(x, y, r * 1.5, 0, Math.PI * 2);
    ctx.fill();
    ctx.globalCompositeOperation = 'source-over';
  };

  Renderer.prototype.drawPlanet = function (ctx, cam, p, pos, timeMs) {
    var th = this.scene.theme;
    var r = p.radius * cam.scale;
    var x = cam.sx(pos.x, 1), y = cam.sy(pos.y, 1);
    var margin = r * 4;
    if (r < 0.6) return;
    if (x < -margin || x > cam.w + margin || y < -margin || y > cam.h + margin) return;

    var focused = (cam.focus === p.index) ? cam.focusStrength : 0;

    // Atmospheric bloom, slightly stronger on the planet the camera is resting
    // on. That is what makes page-to-page navigation feel intentional.
    var glowR = r * (2.5 + focused * 0.7);
    var g = ctx.createRadialGradient(x, y, r * 0.85, x, y, glowR);
    g.addColorStop(0, css(p.atmo, 0.15 + focused * 0.10));
    g.addColorStop(0.45, css(p.atmo, 0.05 + focused * 0.04));
    g.addColorStop(1, css(p.atmo, 0));
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(x, y, glowR, 0, Math.PI * 2);
    ctx.fill();

    if (p.ring) this.drawRingHalf(ctx, p, x, y, r, false);
    this.drawMoons(ctx, cam, p, x, y, timeMs, false);

    var frame = spinFrame(cam, p.spinRate);
    var sp = this.sprite('p' + p.index + '@' + frame, voxelRes(p.radius), 4, {
      surfaces: p.surfaces,
      seed: p.seed,
      bandScale: p.bandScale,
      atmo: p.atmo,
      cityLight: p.cityLight,
      spin: frame * SPIN_STEP
    });
    drawSprite(ctx, sp, x, y, r);

    if (p.ring) this.drawRingHalf(ctx, p, x, y, r, true);
    this.drawMoons(ctx, cam, p, x, y, timeMs, true);
  };

  /*
   * Moons on the far side of their orbit pass behind the planet. Without this
   * split a moon crossing the disc looks pasted on rather than orbiting.
   */
  Renderer.prototype.drawMoons = function (ctx, cam, p, x, y, timeMs, nearSide) {
    var th = this.scene.theme;
    for (var i = 0; i < p.moons.length; i++) {
      var m = p.moons[i];
      var mp = this.scene.orbitPos(
        m.orbit, m.orbit, m.periodMs, m.phase, timeMs, cam.proj, m.planeTilt, m.planeSquash,
        cam.moonAdvance * m.spinRate
      );
      if (mp.front !== nearSide) continue;
      var mr = m.radius * cam.scale;
      if (mr < 0.5) continue;
      var frame = spinFrame(cam, m.spinRate);
      var msp = this.sprite('m' + p.index + '_' + i + '@' + frame, voxelRes(m.radius * 2.4), 4, {
        surfaces: hueRamp(mix(p.hue, 0x8e8e9a, 0.55), th.coolTint, th.sunCore),
        seed: m.seed,
        bandScale: 2.6,
        atmo: p.atmo,
        spin: frame * SPIN_STEP
      });
      drawSprite(ctx, msp, x + mp.x * cam.scale, y + mp.y * cam.scale, mr);
    }
  };

  /*
   * Rings are baked at a reference scale, exactly like the planet bodies, so a
   * ringed world costs two blits regardless of how many quads the ring is made
   * of.
   *
   * The near and far arcs are separate sprites rather than two halves of one.
   * Splitting a single sprite horizontally only works if the ring is level, and
   * it forced the planet cut-out to apply to the whole thing, which is why the
   * near arc used to vanish behind the planet instead of crossing in front of
   * it. Baking the arcs separately also lets the sprite be rolled at draw time
   * without the split falling apart.
   */
  var RING_REF_R = 128;

  Renderer.prototype.ringSprite = function (p, near) {
    var key = 'ring' + p.index + (near ? 'N' : 'F');
    var hit = this.cache[key];
    if (hit) return hit;

    var outer = RING_REF_R * p.ringOuter;
    var inner = RING_REF_R * p.ringInner;
    var w = Math.ceil(outer * 2) + 6;
    var h = Math.ceil(outer * p.ringTilt * 2) + 6;
    var cv = makeCanvas(w, h);
    var ctx = cv.getContext('2d');
    var cx = w / 2, cy = h / 2;

    // The light direction, rotated into the ring's own frame, so the planet's
    // shadow lands correctly once the sprite is rolled at draw time.
    var lc = Math.cos(-p.ringRoll), ls = Math.sin(-p.ringRoll);
    var lx = LIGHT[0] * lc - LIGHT[1] * ls;
    var ly = LIGHT[0] * ls + LIGHT[1] * lc;
    var lm = Math.sqrt(lx * lx + ly * ly);
    lx /= lm; ly /= lm;

    var bands = 13;
    var segments = 210;
    var radialStep = (outer - inner) / (bands - 1);
    var pale = mix(p.hue, 0xffffff, 0.46);
    var warm = mix(p.hue, 0xffffff, 0.16);

    for (var b = 0; b < bands; b++) {
      var f = b / (bands - 1);
      var rr = inner + radialStep * b;
      var ry = rr * p.ringTilt;
      /*
       * Density profile with two divisions rather than one even fade. Real ring
       * systems are banded, and the gaps are most of what stops this reading as
       * a flat washer.
       */
      var dens = 0.42 + 0.58 * Math.sin((0.12 + f * 0.8) * Math.PI);
      if (f > 0.30 && f < 0.38) dens *= 0.18;
      if (f > 0.66 && f < 0.72) dens *= 0.42;
      var bandColor = mix(warm, pale, Math.abs(Math.sin(f * 5.4)));
      var circStep = (2 * Math.PI * rr) / segments;
      var quad = Math.max(1, Math.max(circStep, radialStep) * 1.25);

      for (var s = 0; s < segments; s++) {
        var a = (s / segments) * Math.PI * 2;
        // Near and far are decided by the ring parameter, not by screen
        // position, so rolling the sprite later cannot mix them up.
        if ((Math.sin(a) > 0) !== near) continue;
        var px = Math.cos(a) * rr;
        var py = Math.sin(a) * ry;

        /*
         * The planet casts a shadow across its own rings. Cheap version: a
         * point is shadowed if it lies away from the light and within the
         * planet's radius of the light axis.
         */
        var shade = 1;
        var along = px * lx + py * ly;
        if (along < 0) {
          var perp = Math.abs(-px * ly + py * lx);
          shade = lerp(0.22, 1, smoothstep(RING_REF_R * 0.72, RING_REF_R * 1.2, perp));
        }

        ctx.fillStyle = css(bandColor, 0.34 * dens * shade);
        ctx.fillRect(cx + px - quad / 2, cy + py - quad / 2, quad, quad);
      }
    }

    if (!near) {
      // Only the far arc is hidden by the planet. The near arc must keep its
      // pixels over the body, because that is the half that crosses in front.
      ctx.globalCompositeOperation = 'destination-out';
      ctx.beginPath();
      ctx.arc(cx, cy, RING_REF_R * 1.005, 0, Math.PI * 2);
      ctx.fillStyle = '#000';
      ctx.fill();
      ctx.globalCompositeOperation = 'source-over';
    }

    this.cache[key] = cv;
    return cv;
  };

  Renderer.prototype.drawRingHalf = function (ctx, p, x, y, r, nearHalf) {
    var sp = this.ringSprite(p, nearHalf);
    var k = r / RING_REF_R;
    var dw = sp.width * k, dh = sp.height * k;
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(p.ringRoll);
    ctx.imageSmoothingEnabled = true;
    ctx.drawImage(sp, -dw / 2, -dh / 2, dw, dh);
    ctx.restore();
  };

  Renderer.prototype.drawMotes = function (ctx, cam) {
    var motes = this.scene.motes;
    for (var i = 0; i < motes.length; i++) {
      var m = motes[i];
      var x = cam.sx(m.x, m.depth), y = cam.sy(m.y, m.depth);
      if (x < 0 || y < 0 || x > cam.w || y > cam.h) continue;
      ctx.fillStyle = css(m.color, m.alpha);
      ctx.fillRect(x - m.size / 2, y - m.size / 2, m.size, m.size);
    }
  };

  // ------------------------------------------------------------------
  // Event visuals
  // ------------------------------------------------------------------

  Renderer.prototype.drawEvent = function (ctx, cam, ev, w, h) {
    var th = this.scene.theme;
    var rng = new Rng(ev.seed);
    var p = ev.progress;

    if (ev.kind === 'comet' || ev.kind === 'shootingStar') {
      var fast = ev.kind === 'shootingStar';
      var dir = rng.f() < 0.5 ? 1 : -1;
      // A shallow diagonal reads better than a horizontal streak, and matches
      // how the concept art frames it.
      var x0 = dir > 0 ? -0.2 * w : 1.2 * w;
      var x1 = dir > 0 ? 1.2 * w : -0.2 * w;
      var y0 = rng.range(0.06, 0.30) * h;
      var y1 = y0 + rng.range(0.16, 0.38) * h;

      var tp = fast ? clamp01(p * 3.4) : p;
      var fade = Math.sin(clamp01(tp) * Math.PI);
      if (fade <= 0.002) return;

      var x = lerp(x0, x1, tp), y = lerp(y0, y1, tp);
      var vx = x1 - x0, vy = y1 - y0;
      var vlen = Math.sqrt(vx * vx + vy * vy);
      vx /= vlen; vy /= vlen;

      var minDim = Math.min(w, h);
      var head = Math.max(2, minDim * (fast ? 0.004 : 0.007));
      var tailLen = minDim * (fast ? 0.09 : 0.20);
      var steps = 46;

      ctx.globalCompositeOperation = 'lighter';
      for (var i = 0; i < steps; i++) {
        var f = i / steps;
        // Squared taper: dense and bright near the head, thinning to nothing.
        var s = head * Math.pow(1 - f, 0.75) * 1.6;
        if (s < 0.6) break;
        ctx.fillStyle = css(mix(0xffffff, th.atmos[1], Math.pow(f, 0.6)),
                            fade * (1 - f) * (1 - f) * 0.55);
        ctx.fillRect(x - vx * f * tailLen - s / 2, y - vy * f * tailLen - s / 2, s, s);
      }
      var gg = ctx.createRadialGradient(x, y, 0, x, y, head * 3.4);
      gg.addColorStop(0, css(0xffffff, fade * 0.9));
      gg.addColorStop(0.35, css(th.atmos[1], fade * 0.4));
      gg.addColorStop(1, css(th.atmos[1], 0));
      ctx.fillStyle = gg;
      ctx.beginPath(); ctx.arc(x, y, head * 3.4, 0, Math.PI * 2); ctx.fill();
      ctx.globalCompositeOperation = 'source-over';
      return;
    }

    if (ev.kind === 'satellite' || ev.kind === 'ship') {
      var sy = rng.range(0.25, 0.7) * h;
      var sx = lerp(-40, w + 40, p);
      var f2 = Math.sin(p * Math.PI);
      var bob = Math.sin(p * Math.PI * 6) * 3;
      ctx.fillStyle = css(0xd8dce8, f2 * 0.85);
      ctx.fillRect(sx - 4, sy + bob - 2, 8, 4);
      ctx.fillStyle = css(th.sunMid, f2 * 0.9);
      ctx.fillRect(sx - 7, sy + bob - 1, 3, 2);
      ctx.fillStyle = css(th.atmos[0], f2 * 0.5);
      ctx.fillRect(sx + 5, sy + bob - 1, 10, 2);
      return;
    }

    if (ev.kind === 'twinkle' || ev.kind === 'starPulse') {
      var n = ev.kind === 'starPulse' ? 5 : 2;
      for (var k = 0; k < n; k++) {
        var st = this.scene.stars[(hashInt(ev.seed + k) >>> 4) % this.scene.stars.length];
        var px = cam.sx(st.x, st.depth), py = cam.sy(st.y, st.depth);
        var amt = Math.sin(clamp01(p - k * 0.08) * Math.PI);
        if (amt <= 0) continue;
        var rr = 3 + amt * 16;
        var g2 = ctx.createRadialGradient(px, py, 0, px, py, rr);
        g2.addColorStop(0, css(st.color, amt * 0.8));
        g2.addColorStop(1, css(st.color, 0));
        ctx.fillStyle = g2;
        ctx.beginPath(); ctx.arc(px, py, rr, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = css(0xffffff, amt * 0.55);
        ctx.fillRect(px - rr * 0.9, py - 0.7, rr * 1.8, 1.4);
        ctx.fillRect(px - 0.7, py - rr * 0.9, 1.4, rr * 1.8);
      }
      return;
    }

    if (ev.kind === 'aurora') {
      var amt3 = Math.sin(p * Math.PI);
      var baseY = h * 0.30;
      for (var b2 = 0; b2 < 3; b2++) {
        ctx.beginPath();
        ctx.strokeStyle = css(th.atmos[b2 % th.atmos.length], amt3 * 0.13);
        ctx.lineWidth = 26 + b2 * 16;
        for (var xx = -20; xx <= w + 20; xx += 12) {
          var yy = baseY + b2 * 26 +
            Math.sin(xx * 0.004 + p * 1.6 + b2) * 26 +
            Math.sin(xx * 0.011 - p * 1.1) * 11;
          if (xx === -20) ctx.moveTo(xx, yy); else ctx.lineTo(xx, yy);
        }
        ctx.stroke();
      }
      return;
    }

    if (ev.kind === 'iceDrift') {
      var amt4 = Math.sin(p * Math.PI);
      for (var d2 = 0; d2 < 34; d2++) {
        var dx2 = (rng.f() * 1.2 - 0.1) * w;
        var dy2 = rng.f() * h;
        var drift = p * 26 * rng.range(0.4, 1.6);
        var sz2 = rng.range(1.4, 3.2);
        ctx.fillStyle = css(th.atmos[d2 % th.atmos.length], amt4 * rng.range(0.15, 0.45));
        ctx.fillRect(dx2 + drift, dy2 - drift * 0.35, sz2, sz2);
      }
    }
    // 'flare' and 'moonTransit' are handled inside drawSun / orbital motion.
  };


  
V.Renderer = Renderer; V.voxelRes = voxelRes;
})(typeof window !== 'undefined' ? window : this);



