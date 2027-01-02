/*
 * The world model and the camera.
 *
 * Positions are derived from a timestamp rather than accumulated, so the scene
 * can be reconstructed at any instant without having simulated the interval.
 */
(function (global) {
  'use strict';
  var V = global.Voxel = global.Voxel || {};
  var Rng = V.Rng, hashInt = V.hashInt, themeById = V.themeById, hueRamp = V.hueRamp;
  var lerp = V.lerp, clamp = V.clamp, clamp01 = V.clamp01, smoothstep = V.smoothstep;

  var ORBIT_SQUASH = 0.19;    // base vertical foreshortening of the orbital plane
  var HOUR = 3600000;

  /*
   * Worlds within this many world units of each other in x are framed as one
   * composition rather than as separate pages.
   *
   * Bounded so a whole group stays on screen: every member sits within
   * CLUSTER_W / 2 of the stop, so CLUSTER_W / 2 plus the largest planet radius
   * must not exceed half the cover view.
   */
  var CLUSTER_W = 260;

  /*
   * The same bound vertically. Once orbits stopped being coplanar, two worlds
   * could sit close in x but far apart in y, and framing their midpoint put
   * both off the top and bottom of the screen.
   */
  var CLUSTER_H = 300;

  /* Sentinel focus index meaning "the star" rather than a numbered world. */
  var SUN_FOCUS = -1;

  /*
   * How far the bodies turn on their axes across a full sweep of the home
   * screen, in radians. Deliberately less than a quarter turn: this is meant to
   * register as "the world moved a little" rather than as a spinning globe.
   */
  var SPIN_SWEEP = 1.5;

  /*
   * Axial rotation is quantised to this step, and each step is a separately
   * cached sprite. Bounding the sweep bounds the number of frames that can ever
   * exist, which is what keeps a rotating world from being a memory leak.
   */
  var SPIN_STEP = 0.0982;   // 5.6 degrees

  /* Reference radius and exponent for the sublinear vertical mapping. */
  /* How far a world may drift either side of its station, in radians. */
  var STATION_WOBBLE = 0.05;

  /* How far moons advance around their planet across a full sweep. */
  var MOON_SWEEP = 1.1;

  var VERT_REF = 1200;
  var VERT_EXP = 0.70;

  /* ------------------------------------------------------------------
   * Projection
   * ------------------------------------------------------------------
   *
   * Everything orbital is a circle in a plane, viewed at an angle. The
   * projection turns (radius, angle) into screen-space offsets, and carries the
   * two things the camera is allowed to change as you travel:
   *
   *   squash - how far above the orbital plane we are. Low is edge-on, high
   *            looks down on the system. Varying it as you swipe is what makes
   *            the unfolded view feel like orbiting rather than panning.
   *   roll   - a small rotation of the whole scene, for the same reason.
   *
   * Each orbit additionally carries its own tilt and squash multiplier, so the
   * worlds are not all sitting on one flat disc.
   */
  function Projection(squash, roll) {
    this.squash = squash;
    this.cosRoll = Math.cos(roll);
    this.sinRoll = Math.sin(roll);
  }

  /*
   * How far a body swings vertically for a given orbit radius.
   *
   * Deliberately sublinear. With a flat multiplier the outermost worlds swing
   * several times further up and down than the innermost, so the camera lurches
   * when travelling between them while the inner system looks pinned to a line.
   * Compressing the top end and lifting the bottom end evens the vertical
   * spread across the whole system. It is not physical, but neither is a
   * foreshortened diagram of six colour-coded worlds.
   */
  function verticalRadius(orbit) {
    return VERT_REF * Math.pow(orbit / VERT_REF, VERT_EXP);
  }

  Projection.prototype.point = function (orbit, vOrbit, angle, planeTilt, planeSquash) {
    var wx = Math.cos(angle) * orbit;
    var sinA = Math.sin(angle);

    var px = wx;
    var py = sinA * vOrbit * this.squash * planeSquash;

    // The orbit's own inclination, as a rotation of its projected ellipse.
    var ct = Math.cos(planeTilt), st = Math.sin(planeTilt);
    var tx = px * ct - py * st;
    var ty = px * st + py * ct;

    return {
      x: tx * this.cosRoll - ty * this.sinRoll,
      y: tx * this.sinRoll + ty * this.cosRoll,
      front: sinA > 0
    };
  };

  /* ------------------------------------------------------------------
   * Scene
   * ------------------------------------------------------------------ */

  function strSeed(s) {
    var h = 0;
    for (var i = 0; i < s.length; i++) h = (Math.imul(h, 31) + s.charCodeAt(i)) | 0;
    return h;
  }

  function Scene(themeId) {
    this.theme = themeById(themeId);
    this.build();
  }

  Scene.prototype.build = function () {
    var th = this.theme;
    var rng = new Rng(hashInt(strSeed(th.id)));
    var i;

    this.sunRadius = 132;

    /*
     * Stations, not orbit radii, are the primary layout decision.
     *
     * Camera stops are the bodies, so how evenly the camera travels between
     * pages is decided entirely by how evenly the bodies are spread across x.
     * These targets put four worlds either side of the star at matching
     * distances, so the star and its worlds land on an evenly spaced ladder of
     * nine: -4 .. 0 .. +4. Nine is chosen so the common page counts subdivide
     * it cleanly — five pages take every second rung, three take every fourth —
     * which is what turns "even ladder" into "even swipe".
     *
     * Each orbit radius is then derived from the station its world has to
     * reach, rather than the other way round.
     */
    var STATIONS = [800, 800, 1600, 1600, 2400, 2400, 3200, 3200];
    var radii = [];

    // Each world gets its own hue, so a system reads as a set of distinct
    // places rather than one rock repeated six times.
    var hueOrder = th.hues.slice();
    for (i = hueOrder.length - 1; i > 0; i--) {
      var swap = rng.int(i + 1);
      var tmp = hueOrder[i]; hueOrder[i] = hueOrder[swap]; hueOrder[swap] = tmp;
    }

    this.planets = [];
    for (i = 0; i < STATIONS.length; i++) {
      var big = (i === 3 || i === 6);
      // The order of these draws is load-bearing: it has to match the Kotlin
      // engine exactly, or the device builds a different system than the one
      // the art was tuned against.
      var radius = big ? rng.range(118, 134) : rng.range(88, 104);
      /*
       * A world holds its station and librates gently around it rather than
       * running a full orbit.
       *
       * This is the one place the physics is given up deliberately. Free orbits
       * put worlds wherever they happen to be, which made one swipe cross the
       * system and the next barely move. Since orbit paths are not drawn, a
       * world drifting a few degrees is indistinguishable from one completing a
       * circuit — and the drift is what keeps the system from looking pinned.
       */
      var side = (i % 2 === 0) ? -1 : 1;
      var target = STATIONS[i] * rng.range(0.94, 1.06);
      // How far along its own radius the world sits. The orbit follows from it.
      var reach = rng.range(0.86, 0.95);
      var orbit = target / reach;
      radii.push(orbit);
      var station = Math.acos(clamp(side * reach, -1, 1)) * (rng.f() < 0.5 ? 1 : -1);
      var periodMs = rng.range(8, 40) * HOUR;
      var wobblePhase = rng.f() * Math.PI * 2;
      var seed = rng.next() | 0;
      var ring = big || rng.f() < 0.22;
      var ringTilt = rng.range(0.16, 0.30);
      var ringInner = rng.range(1.35, 1.50);
      var ringOuter = rng.range(1.80, 2.05);
      // Rings are not all horizontal. Axial tilt is arbitrary in reality, and a
      // row of perfectly level rings reads as clip art.
      var ringRoll = rng.range(-0.55, 0.55);
      var cityLight = rng.f() < 0.55 ? th.cityLight : 0;
      var bandScale = th.bandScale * rng.range(0.82, 1.25);
      // Its own orbital plane, so worlds are not all strung along one axis.
      // Inclination is the dominant contributor to vertical travel: a tilt
      // applied to an orbit thousands of units wide throws its world a long way
      // up or down. Kept small enough to read as non-coplanar without making
      // the camera lurch between pages.
      var planeTilt = rng.range(-0.13, 0.13);
      var planeSquash = rng.range(0.60, 1.05);
      var spinRate = rng.range(0.45, 1.35) * (rng.f() < 0.5 ? 1 : -1);
      var moonCount = rng.f() < 0.35 ? 2 : (rng.f() < 0.75 ? 1 : 0);

      var moons = [];
      for (var m = 0; m < moonCount; m++) {
        moons.push({
          orbit: radius * rng.range(1.9, 3.1),
          radius: radius * rng.range(0.20, 0.32),
          periodMs: rng.range(2.5, 9) * HOUR,
          phase: rng.f() * Math.PI * 2,
          seed: rng.next() | 0,
          planeTilt: rng.range(-0.9, 0.9),
          planeSquash: rng.range(0.4, 1.9),
          spinRate: rng.range(0.5, 1.6) * (rng.f() < 0.5 ? 1 : -1)
        });
      }

      var hue = hueOrder[i % hueOrder.length];
      this.planets.push({
        index: i,
        orbit: orbit,
        vOrbit: verticalRadius(orbit),
        radius: radius,
        hue: hue,
        surfaces: hueRamp(hue, th.coolTint, th.sunCore),
        periodMs: periodMs,
        station: station,
        wobblePhase: wobblePhase,
        seed: seed,
        ring: ring,
        ringTilt: ringTilt,
        ringInner: ringInner,
        ringOuter: ringOuter,
        ringRoll: ringRoll,
        atmo: th.atmos[i % th.atmos.length],
        cityLight: cityLight,
        bandScale: bandScale,
        planeTilt: planeTilt,
        planeSquash: planeSquash,
        spinRate: spinRate,
        moons: moons
      });
    }

    // Asteroid belt between the third and fourth orbits.
    this.belt = [];
    var beltR = (radii[4] + radii[5]) / 2;
    for (i = 0; i < 210; i++) {
      var rockOrbit = beltR + rng.range(-120, 120);
      this.belt.push({
        orbit: rockOrbit,
        vOrbit: verticalRadius(rockOrbit),
        size: rng.range(3.5, 9),
        variant: rng.int(4),
        periodMs: rng.range(40, 90) * HOUR,
        phase: rng.f() * Math.PI * 2,
        shade: rng.range(0.55, 1.0),
        planeTilt: rng.range(-0.06, 0.06),
        planeSquash: rng.range(0.85, 1.15)
      });
    }

    /*
     * The sky is drawn at a fixed scale rather than the camera's, so star
     * density stays constant whether you are zoomed into one world or looking
     * at the whole system. Treating stars as being effectively at infinity is
     * both physically right and the only way the field does not visibly thin
     * out and leave the top and bottom of the screen looking cut off.
     */
    this.stars = [];
    for (i = 0; i < 1100; i++) {
      var bright = Math.pow(rng.f(), 2.1);
      this.stars.push({
        x: rng.range(-6000, 6000),
        y: rng.range(-3200, 3200),
        depth: rng.range(0.06, 0.42),
        size: bright > 0.86 ? rng.range(2.2, 3.4) : rng.range(1.0, 2.0),
        alpha: 0.14 + bright * 0.6,
        color: th.starTints[rng.int(th.starTints.length)],
        glint: bright > 0.93
      });
    }

    // Dust motes drawn in front of everything with strong parallax.
    this.motes = [];
    for (i = 0; i < 40; i++) {
      this.motes.push({
        x: rng.range(-3000, 3000),
        y: rng.range(-900, 900),
        depth: rng.range(1.15, 1.45),
        size: rng.range(1.6, 3.2),
        alpha: rng.range(0.05, 0.16),
        color: th.atmos[rng.int(th.atmos.length)]
      });
    }
  };

  // Orbital position at a given instant. Pure function of the clock.
  /*
   * Orbital position at a given instant. Pure function of the clock.
   *
   * vOrbit is the vertical radius; callers pass the compressed value for bodies
   * orbiting the star and the plain radius for moons, whose orbits are small
   * enough that compressing them would exaggerate rather than calm them.
   */
  Scene.prototype.orbitPos = function (
    orbit, vOrbit, periodMs, phase, timeMs, proj, planeTilt, planeSquash, angleOffset
  ) {
    var a = phase + (timeMs / periodMs) * Math.PI * 2 + (angleOffset || 0);
    return proj.point(orbit, vOrbit, a, planeTilt, planeSquash);
  };

  Scene.prototype.planetPos = function (p, timeMs, proj) {
    var a = p.station +
      STATION_WOBBLE * Math.sin((timeMs / p.periodMs) * Math.PI * 2 + p.wobblePhase);
    return proj.point(p.orbit, p.vOrbit, a, p.planeTilt, p.planeSquash);
  };

  /*
   * Centre of a group's extent, not the mean of its members. The mean is
   * pulled around by clustering, which can push an outlying world past the
   * screen edge; the extent midpoint keeps every member within half the group's
   * span of centre.
   */
  function extentStop(group) {
    var minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity, k;
    for (k = 0; k < group.length; k++) {
      if (group[k].x < minX) minX = group[k].x;
      if (group[k].x > maxX) maxX = group[k].x;
      if (group[k].y < minY) minY = group[k].y;
      if (group[k].y > maxY) maxY = group[k].y;
    }
    var cx = (minX + maxX) / 2, cy = (minY + maxY) / 2;
    var best = group[0], bd = Infinity;
    for (k = 0; k < group.length; k++) {
      var d = Math.abs(group[k].x - cx);
      if (d < bd) { bd = d; best = group[k]; }
    }
    return { x: cx, y: cy, i: best.i };
  }

  /* Which stop home-screen page k should frame. */
  function stopForPage(k, pages, stopCount) {
    var s = Math.round(k * (stopCount - 1) / (pages - 1));
    return Math.max(0, Math.min(stopCount - 1, s));
  }

  /*
   * When there are more bodies than pages, choose which ones to visit.
   *
   * Taking them at evenly spaced *indices* is the obvious thing and it is
   * wrong: it ignores where the bodies actually are, so skipping one leaves a
   * double-length hop. Picking the subset whose gaps are most equal is what
   * makes every swipe travel about the same distance. The endpoints are always
   * kept so the camera still reaches both ends of the system.
   */
  function evenSubset(path, pages) {
    var m = path.length;
    if (pages >= m) return null;
    if (pages < 2) return [path[0]];

    var pick = [];
    var best = null, bestCost = Infinity;
    var need = pages - 2;              // interior stops to choose
    var pool = m - 2;                  // interior candidates

    // Small by construction (a handful of bodies), so exhaustive is fine.
    var combo = new Array(need);
    (function choose(start, depth) {
      if (depth === need) {
        pick.length = 0;
        pick.push(path[0]);
        for (var q = 0; q < need; q++) pick.push(path[combo[q]]);
        pick.push(path[m - 1]);
        var mean = (pick[pick.length - 1].x - pick[0].x) / (pick.length - 1);
        var cost = 0;
        for (var g = 1; g < pick.length; g++) {
          var d = (pick[g].x - pick[g - 1].x) - mean;
          cost += d * d;
        }
        if (cost < bestCost) { bestCost = cost; best = pick.slice(); }
        return;
      }
      for (var i = start; i <= pool - (need - depth); i++) {
        combo[depth] = i + 1;
        choose(i + 1, depth + 1);
      }
    })(0, 0);

    return best;
  }

  /*
   * pageCount is the launcher's page count, or 0 if unknown. It matters:
   * without it, offsets are spread evenly along the polyline and only the first
   * and last pages are guaranteed to land on a stop. With it, page k maps to a
   * specific stop, so every page frames a composition.
   */
  Scene.prototype.cameraPath = function (offset, pageCount, timeMs, proj) {
    var pts = [];
    var i;
    for (i = 0; i < this.planets.length; i++) {
      var pos = this.planetPos(this.planets[i], timeMs, proj);
      pts.push({ x: pos.x, y: pos.y, i: i });
    }
    /*
     * The star is a destination too. Leaving it out meant a page next to it
     * framed a planet with half a sun hanging off the edge; including it means
     * you either arrive at the star deliberately or see it framed with its
     * closest world.
     */
    pts.push({ x: 0, y: 0, i: SUN_FOCUS });
    pts.sort(function (a, b) { return a.x - b.x; });

    var stops = [];
    var group = [pts[0]];
    for (i = 1; i < pts.length; i++) {
      // Chain from the group's first member so the total span stays bounded in
      // both axes.
      if (pts[i].x - group[0].x < CLUSTER_W &&
          Math.abs(pts[i].y - group[0].y) < CLUSTER_H) {
        group.push(pts[i]);
      } else {
        stops.push(extentStop(group));
        group = [pts[i]];
      }
    }
    stops.push(extentStop(group));
    // Degenerate case: everything bunched into one group would leave the camera
    // unable to move, so fall back to one stop per world.
    var path = stops.length < 2 ? pts : stops;

    var stopCount = path.length;
    var pages = pageCount >= 2 ? pageCount : stopCount;
    if (pages < 2 || stopCount < 2) {
      return { x: path[0].x, y: path[0].y * 0.68, focus: path[0].i, focusStrength: 1 };
    }

    // Prefer visiting a subset whose spacing is even over visiting every body.
    var even = evenSubset(path, pages);
    if (even) { path = even; stopCount = even.length; }

    var pageF = clamp01(offset) * (pages - 1);
    var k0 = Math.min(Math.floor(pageF), pages - 2);
    var f = pageF - k0;
    var sf = f * f * (3 - 2 * f); // ease between destinations

    var a = path[stopForPage(k0, pages, stopCount)];
    var b = path[stopForPage(k0 + 1, pages, stopCount)];
    return {
      x: lerp(a.x, b.x, sf),
      /*
       * Partial vertical compensation. Full compensation frames each world
       * perfectly but makes the camera lurch up and down between pages; none of
       * it strands worlds against the top edge. Since the orbits themselves are
       * no longer wildly spread vertically, two thirds keeps everything framed
       * while roughly halving the swing.
       */
      y: lerp(a.y, b.y, sf) * 0.68,
      focus: sf < 0.5 ? a.i : b.i,
      focusStrength: 1 - Math.abs(sf - 0.5) * 2
    };
  };

  /* ------------------------------------------------------------------
   * Camera
   * ------------------------------------------------------------------
   *
   * The fold is expressed purely through aspect ratio, which is the only signal
   * a wallpaper engine reliably gets. The thresholds are deliberately wide: the
   * 2026 foldables ship with quite different panels (a 16:10 cover and 4:3
   * inner on the Fold 8, a 21:9 cover and near-square inner on the Ultra), and
   * anything narrower than square is a cover screen either way.
   */

  var COVER_ASPECT = 0.78;
  var OPEN_ASPECT = 1.08;
  var COVER_VIS_W = 600;     // world units visible across the cover screen
  var OPEN_VIS_W = 3200;     // world units visible across the inner screen

  /*
   * The sky's scale. Fixed, unlike the camera's, so star density and star size
   * are identical folded and unfolded.
   */
  var STAR_SCALE = 0.62;

  /* How much the viewing angle changes across a full sweep, when unfolded. */
  var MAX_ROLL = 0.15;
  var SQUASH_SWING = 0.85;

  function openFromAspect(w, h) {
    return smoothstep(0, 1, clamp01((w / h - COVER_ASPECT) / (OPEN_ASPECT - COVER_ASPECT)));
  }

  function Camera(w, h, offset, pageCount, openAmount, scene, timeMs) {
    this.w = w; this.h = h;
    var t = clamp01(openAmount);
    this.open = t;
    var o = clamp01(offset);
    this.offset = o;

    // Perceptual zoom is geometric, not linear, or the midpoint of an unfold
    // animation looks wrong.
    var visW = Math.exp(lerp(Math.log(COVER_VIS_W), Math.log(OPEN_VIS_W), t));
    this.scale = w / visW;
    this.starScale = STAR_SCALE;

    /*
     * Travelling should change the viewpoint, not just the crop. Both of these
     * are scaled by how open the device is: on the cover screen each page needs
     * to be a stable, composed still, but on the big screen the payoff is
     * feeling like you are moving around the system.
     */
    var swing = (o - 0.5) * 2;
    /*
     * Unfolding also raises the viewpoint. Folded you are close to the plane,
     * looking along it; opened you rise above the system and look down on it.
     * That is a real perspective change rather than a crop, and it fills the
     * much squarer inner screen instead of leaving a thin band in a lot of
     * black.
     */
    var baseSquash = ORBIT_SQUASH * lerp(1.0, 1.75, t);
    this.proj = new Projection(
      baseSquash * (1 + swing * SQUASH_SWING * 0.5 * t),
      swing * MAX_ROLL * t
    );

    // How far the bodies have turned on their axes.
    this.spin = o * SPIN_SWEEP;
    // Moons orbit in hours, so across a half-second swipe they are frozen.
    // Advancing them with the scroll offset is what makes them read as moving
    // around their planet rather than pinned to it.
    this.moonAdvance = o * MOON_SWEEP;

    var path = scene.cameraPath(offset, pageCount, timeMs, this.proj);
    // Only a light pull toward the system centre when open: the point of the
    // wider view is that swiping actually takes you somewhere.
    this.x = path.x * (1 - t * 0.12);
    // Vertical travel is damped harder than horizontal, and harder still when
    // open. The camera still has to follow worlds up and down or they end up
    // stranded against an edge, so the real control on how far it swings is the
    // vertical spread of the orbits themselves.
    this.y = path.y * (1 - t * 0.55);
    this.focus = path.focus;
    this.focusStrength = path.focusStrength * (1 - t * 0.5);

    this.cx = w / 2;
    this.cy = h * lerp(0.53, 0.5, t);

    /*
     * Diffuse light (star halo, the background band) is scaled down hard when
     * zoomed in. Physically we are inside the glow at cover zoom, but the design
     * goal is a near-black cover screen, and an unattenuated halo swamps it.
     */
    this.ambient = lerp(0.22, 1, t);
  }

  Camera.prototype.sx = function (worldX, depth) {
    return (worldX - this.x * depth) * this.scale + this.cx;
  };
  Camera.prototype.sy = function (worldY, depth) {
    return (worldY - this.y * depth) * this.scale + this.cy;
  };

  /* The sky does not zoom, so it gets its own transform. */
  Camera.prototype.skyX = function (x, depth) {
    return (x - this.x * depth) * this.starScale + this.cx;
  };
  Camera.prototype.skyY = function (y, depth) {
    return (y - this.y * depth) * this.starScale + this.cy;
  };

  V.Scene = Scene; V.Camera = Camera; V.Projection = Projection;
  V.openFromAspect = openFromAspect;
  V.ORBIT_SQUASH = ORBIT_SQUASH; V.CLUSTER_W = CLUSTER_W;
  V.SPIN_SWEEP = SPIN_SWEEP; V.SPIN_STEP = SPIN_STEP;
  V.CLUSTER_H = CLUSTER_H; V.SUN_FOCUS = SUN_FOCUS;
  V.COVER_VIS_W = COVER_VIS_W; V.OPEN_VIS_W = OPEN_VIS_W;
})(typeof window !== 'undefined' ? window : this);














