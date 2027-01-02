/*
 * Interactive preview harness.
 *
 * This is not a mockup: it drives the real renderer at real Fold panel
 * resolutions, and it mirrors the wallpaper service's frame scheduler exactly
 * (same easing constants, same idle behaviour, same event schedule). What you
 * see here is what the device draws.
 *
 * The one honest difference is that the browser canvas is displayed scaled down
 * via CSS, so it looks like a phone on a desk rather than a phone in your hand.
 * The renderer still receives true device pixel dimensions.
 */
(function (global) {
  'use strict';

  var V = global.Voxel;

  // Real panel dimensions. Samsung split the 2026 line into two book
  // foldables with quite different screens, so both are here; the engine's
  // fold detection is deliberately loose enough to handle either.
  var DEVICES = {
    fold8: {
      name: 'Z Fold 8',
      cover: { w: 1248, h: 1972, label: 'Cover Â· 5.5" Â· 16:10' },
      open: { w: 2448, h: 1848, label: 'Unfolded Â· 7.6" Â· 4:3' }
    },
    fold8ultra: {
      name: 'Z Fold 8 Ultra',
      cover: { w: 1080, h: 2520, label: 'Cover Â· 6.5" Â· 21:9' },
      open: { w: 2504, h: 2256, label: 'Unfolded Â· 8.0" Â· ~1.11:1' }
    }
  };

  var PAGES = 5;

  // Must match VoxelWallpaperService.
  var OFFSET_EASE = 0.15;
  var OPEN_EASE = 0.11;
  var MIN_SLEEP_MS = 1000;
  var MAX_SLEEP_MS = 5 * 60000;

  /*
   * On the phone the launcher streams intermediate offsets while your finger
   * is down, so the camera tracks the gesture continuously. A key press has no
   * gesture to track, so the preview synthesises one; otherwise page changes
   * here feel far snappier than they will on the device.
   */
  var SWIPE_MS = 420;

  /* How long the panel takes to change shape. */
  var FOLD_MS = 620;

  var state = {
    deviceId: 'fold8',
    themeId: 'lumina',
    panel: 'cover',
    page: 2,
    targetOffset: 0.5,
    currentOffset: 0.5,
    targetOpen: 0,
    currentOpen: 0,
    speed: 1,
    clockOffset: 0,
    dragging: false,
    foldFrom: { w: 0, h: 0 },
    foldTo: { w: 0, h: 0 },
    foldStart: 0,
    swipeFrom: 0,
    swipeTo: 0.5,
    swipeStart: 0,
    swiping: false,
    idleTimer: null,
    rafId: null
  };

  function device() { return DEVICES[state.deviceId]; }

  var renderers = {};
  function renderer() {
    if (!renderers[state.themeId]) {
      renderers[state.themeId] = new V.Renderer(new V.Scene(state.themeId));
    }
    var r = renderers[state.themeId];
    // On the device this is learned from the launcher's xStep.
    r.pageCount = PAGES;
    return r;
  }
  function theme() { return V.themeById(state.themeId); }

  var startedAt = Date.now();
  function clock() {
    return startedAt + (Date.now() - startedAt) * state.speed + state.clockOffset;
  }

  // ------------------------------------------------------------------
  // DOM
  // ------------------------------------------------------------------

  var canvas = document.getElementById('screen');
  var ctx = canvas.getContext('2d');
  var shell = document.getElementById('shell');
  var dotsEl = document.getElementById('dots');
  var statusEl = document.getElementById('status');
  var nextEvEl = document.getElementById('nextev');
  var clockEl = document.getElementById('clock');
  var blurbEl = document.getElementById('blurb');

  function applyPanel(immediate) {
    var p = device()[state.panel];
    state.foldFrom = { w: canvas.width, h: canvas.height };
    state.foldTo = { w: p.w, h: p.h };
    document.getElementById('panel-label').textContent = p.label;

    if (immediate || !state.foldFrom.w || state.foldFrom.w < 2) {
      state.foldStart = 0;
      setSurface(p.w, p.h);
      state.currentOpen = state.targetOpen;
    } else {
      /*
       * Animate the surface itself rather than CSS-scaling a canvas that has
       * already jumped to the new panel size. Scaling the box while the backing
       * store is a different shape stretches the render for the whole
       * transition and then pops when it lands, which is exactly the halting
       * fold this replaced.
       */
      state.foldStart = performance.now();
    }
    wake();
  }

  /** Resize the backing store and the displayed box together, always in step. */
  function setSurface(w, h) {
    canvas.width = Math.round(w);
    canvas.height = Math.round(h);
    var d = device();
    var scale = Math.min(
      620 / Math.max(d.cover.w, d.open.w),
      660 / Math.max(d.cover.h, d.open.h)
    );
    shell.style.width = Math.round(w * scale) + 'px';
    shell.style.height = Math.round(h * scale) + 'px';
    state.targetOpen = V.openFromAspect(canvas.width, canvas.height);
  }

  function buildDots() {
    dotsEl.innerHTML = '';
    for (var i = 0; i < PAGES; i++) {
      (function (i) {
        var d = document.createElement('button');
        d.className = 'dot';
        d.title = 'Page ' + (i + 1);
        d.onclick = function () { goToPage(i); };
        dotsEl.appendChild(d);
      })(i);
    }
  }

  function refreshDots() {
    var kids = dotsEl.children;
    for (var i = 0; i < kids.length; i++) {
      kids[i].className = 'dot' + (i === state.page ? ' on' : '');
    }
  }

  function goToPage(i, gesture) {
    state.page = Math.max(0, Math.min(PAGES - 1, i));
    var target = PAGES > 1 ? state.page / (PAGES - 1) : 0.5;
    if (gesture === false) {
      state.targetOffset = target;
      state.swiping = false;
    } else {
      // Synthesise the finger movement a launcher would have reported.
      state.swipeFrom = state.targetOffset;
      state.swipeTo = target;
      state.swipeStart = performance.now();
      state.swiping = state.swipeFrom !== target;
      if (!state.swiping) state.targetOffset = target;
    }
    refreshDots();
    wake();
  }

  // ------------------------------------------------------------------
  // Frame scheduler â€” mirrors VoxelWallpaperService.drawFrame
  // ------------------------------------------------------------------

  function wake() {
    if (state.idleTimer) { clearTimeout(state.idleTimer); state.idleTimer = null; }
    if (state.rafId) return;
    state.rafId = requestAnimationFrame(drawFrame);
  }

  function drawFrame() {
    state.rafId = null;
    var now = clock();

    var animating = false;

    // Drive the fold: the surface changes shape, and openness follows from the
    // aspect ratio the way it does on the device.
    if (state.foldStart) {
      var ft = (performance.now() - state.foldStart) / FOLD_MS;
      if (ft >= 1) { ft = 1; state.foldStart = 0; }
      var fe = ft * ft * (3 - 2 * ft);
      setSurface(
        state.foldFrom.w + (state.foldTo.w - state.foldFrom.w) * fe,
        state.foldFrom.h + (state.foldTo.h - state.foldFrom.h) * fe
      );
      animating = true;
    }

    // Feed the synthesised swipe into targetOffset, exactly where a launcher's
    // offset callbacks would arrive.
    if (state.swiping) {
      var st = (performance.now() - state.swipeStart) / SWIPE_MS;
      if (st >= 1) { st = 1; state.swiping = false; }
      var se = st * st * (3 - 2 * st);
      state.targetOffset = state.swipeFrom + (state.swipeTo - state.swipeFrom) * se;
      animating = true;
    }

    var dOffset = state.targetOffset - state.currentOffset;
    if (Math.abs(dOffset) > 0.0004) {
      state.currentOffset += dOffset * OFFSET_EASE;
      animating = true;
    } else {
      state.currentOffset = state.targetOffset;
    }

    var dOpen = state.targetOpen - state.currentOpen;
    if (Math.abs(dOpen) > 0.0006) {
      state.currentOpen += dOpen * OPEN_EASE;
      animating = true;
    } else {
      state.currentOpen = state.targetOpen;
    }

    var ev = V.activeEvent(theme(), now);

    renderer().draw(ctx, canvas.width, canvas.height,
      state.currentOffset, now, state.currentOpen);
    state.frames++;
    state.lastDrawAt = Date.now();

    // Time warp is a preview affordance, not device behaviour: it has to keep
    // drawing to show orbital motion.
    if (animating || ev || state.dragging || state.speed > 1) {
      state.rafId = requestAnimationFrame(drawFrame);
      setStatus(ev ? 'drawing Â· ' + kindLabel(ev.kind) : 'drawing');
    } else {
      var wait = Math.min(Math.max(V.nextEventStart(theme(), now) - now, MIN_SLEEP_MS), MAX_SLEEP_MS);
      state.idleTimer = setTimeout(function () {
        state.idleTimer = null;
        wake();
      }, wait / state.speed);
      setStatus('dormant');
    }
  }

  function kindLabel(k) {
    return k.replace(/([A-Z])/g, ' $1').toLowerCase();
  }

  function setStatus(text) {
    statusEl.textContent = text;
    statusEl.className = 'status ' + (text === 'dormant' ? 'idle' : 'busy');
  }

  // ------------------------------------------------------------------
  // Input
  // ------------------------------------------------------------------

  var dragStartX = 0;
  var dragStartOffset = 0;

  shell.addEventListener('pointerdown', function (e) {
    state.dragging = true;
    state.swiping = false;   // a real gesture supersedes a synthesised one
    dragStartX = e.clientX;
    dragStartOffset = state.targetOffset;
    shell.setPointerCapture(e.pointerId);
    wake();
  });

  shell.addEventListener('pointermove', function (e) {
    if (!state.dragging) return;
    // A full-width drag moves one page, same as a launcher swipe.
    var perPage = 1 / (PAGES - 1);
    var delta = -(e.clientX - dragStartX) / shell.clientWidth * perPage;
    state.targetOffset = Math.max(0, Math.min(1, dragStartOffset + delta));
    wake();
  });

  function endDrag(e) {
    if (!state.dragging) return;
    state.dragging = false;
    if (e && e.pointerId !== undefined && shell.hasPointerCapture(e.pointerId)) {
      shell.releasePointerCapture(e.pointerId);
    }
    // A real drag already moved the offset continuously, so snapping to the
    // nearest page should not synthesise a second gesture on top of it.
    goToPage(Math.round(state.targetOffset * (PAGES - 1)));
  }
  shell.addEventListener('pointerup', endDrag);
  shell.addEventListener('pointercancel', endDrag);

  document.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowLeft') { goToPage(state.page - 1); e.preventDefault(); }
    else if (e.key === 'ArrowRight') { goToPage(state.page + 1); e.preventDefault(); }
    else if (e.key === 'f' || e.key === 'F') { toggleFold(); }
  });

  function toggleFold() {
    state.panel = state.panel === 'cover' ? 'open' : 'cover';
    applyPanel(false);
    document.getElementById('fold').classList.toggle('on', state.panel === 'open');
  }
  document.getElementById('fold').onclick = toggleFold;

  var deviceBar = document.getElementById('devices');
  Object.keys(DEVICES).forEach(function (id) {
    var b = document.createElement('button');
    b.className = 'pill sm';
    b.textContent = DEVICES[id].name;
    b.dataset.id = id;
    b.onclick = function () {
      state.deviceId = id;
      for (var i = 0; i < deviceBar.children.length; i++) {
        deviceBar.children[i].classList.toggle('on', deviceBar.children[i].dataset.id === id);
      }
      applyPanel(true);
    };
    deviceBar.appendChild(b);
  });

  // ------------------------------------------------------------------
  // Controls
  // ------------------------------------------------------------------

  var themeBar = document.getElementById('themes');
  V.THEMES.forEach(function (t) {
    var b = document.createElement('button');
    b.className = 'pill';
    b.dataset.id = t.id;

    var sw = document.createElement('span');
    sw.className = 'swatches';
    // Derived from the palette rather than hand-maintained, so a swatch can
    // never disagree with what the theme actually renders.
    t.hues.slice(0, 4).forEach(function (c) {
      var s = document.createElement('i');
      s.style.background = '#' + ('000000' + c.toString(16)).slice(-6);
      sw.appendChild(s);
    });
    b.appendChild(sw);
    b.appendChild(document.createTextNode(t.name));

    b.onclick = function () {
      state.themeId = t.id;
      refreshThemes();
      wake();
    };
    themeBar.appendChild(b);
  });

  function refreshThemes() {
    var kids = themeBar.children;
    for (var i = 0; i < kids.length; i++) {
      kids[i].classList.toggle('on', kids[i].dataset.id === state.themeId);
    }
    blurbEl.textContent = theme().blurb;
  }

  // Speed presets. 1x is the honest one; the others exist because orbital
  // periods are hours to days and you cannot otherwise see the system move.
  var speeds = [
    { label: 'real time', v: 1 },
    { label: '1 min/s', v: 60 },
    { label: '1 hr/s', v: 3600 },
    { label: '1 day/s', v: 86400 }
  ];
  var speedBar = document.getElementById('speeds');
  speeds.forEach(function (s) {
    var b = document.createElement('button');
    b.className = 'pill sm';
    b.textContent = s.label;
    b.dataset.v = s.v;
    b.onclick = function () {
      state.speed = s.v;
      for (var i = 0; i < speedBar.children.length; i++) {
        speedBar.children[i].classList.toggle('on', speedBar.children[i].dataset.v == s.v);
      }
      wake();
    };
    speedBar.appendChild(b);
  });

  /*
   * Jump the clock to the next genuinely scheduled window of this kind, rather
   * than taking a debug path. What plays is what the device would have played.
   */
  var evSel = document.getElementById('event');
  evSel.onchange = function () {
    var kind = this.value;
    this.value = '';
    if (!kind) return;
    var th = theme();
    if (th.events.indexOf(kind) < 0) {
      flash('â€œ' + kindLabel(kind) + 'â€ is not in ' + th.name);
      return;
    }
    var now = clock();
    var slot = Math.floor(now / V.SLOT_MS);
    for (var i = 0; i < 20000; i++) {
      var ev = V.eventForSlot(th, slot + i);
      if (ev && ev.kind === kind && ev.startMs > now) {
        state.clockOffset += (ev.startMs - now) - 250;
        wake();
        flash(kindLabel(kind) + ' incoming');
        return;
      }
    }
  };

  function refreshEventOptions() {
    var th = theme();
    for (var i = 0; i < evSel.options.length; i++) {
      var o = evSel.options[i];
      if (!o.value) continue;
      var has = th.events.indexOf(o.value) >= 0;
      o.disabled = !has;
      o.textContent = o.dataset.label + (has ? '' : ' â€” not in this system');
    }
  }

  var flashTimer = null;
  function flash(msg) {
    var el = document.getElementById('flash');
    el.textContent = msg;
    el.classList.add('show');
    clearTimeout(flashTimer);
    flashTimer = setTimeout(function () { el.classList.remove('show'); }, 1800);
  }

  document.getElementById('shuffle').onclick = function () {
    // Six hours is enough for the inner worlds to visibly rearrange.
    state.clockOffset += 6 * 3600000;
    wake();
    flash('+6 hours');
  };

  // ------------------------------------------------------------------
  // Readouts
  // ------------------------------------------------------------------

  setInterval(function () {
    var now = clock();
    var next = V.nextEventStart(theme(), now);
    var secs = Math.max(0, Math.round((next - now) / 1000));
    nextEvEl.textContent = secs > 90
      ? 'next event in ' + Math.round(secs / 60) + ' min'
      : 'next event in ' + secs + 's';
    clockEl.textContent = new Date(now).toLocaleString(undefined, {
      month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit'
    });
  }, 250);

  // ------------------------------------------------------------------

  buildDots();
  refreshDots();
  refreshThemes();
  refreshEventOptions();
  speedBar.children[0].classList.add('on');
  deviceBar.children[0].classList.add('on');
  applyPanel(true);
  goToPage(state.page, false);

  var origRefresh = refreshThemes;
  refreshThemes = function () { origRefresh(); refreshEventOptions(); };
  themeBar.addEventListener('click', function () { refreshEventOptions(); });
})(typeof window !== 'undefined' ? window : this);

