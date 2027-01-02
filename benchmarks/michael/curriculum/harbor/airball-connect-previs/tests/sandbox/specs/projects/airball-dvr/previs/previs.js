/* previs.js: mockup helpers only (icons, ?query state switches, auto-hide demo, D-pad nav demo). Not product code. */
(function () {
  var S = 'stroke-width="2"';
  var ICONS = {
    play: '<path class="f" d="M7 4.5v15l12.5-7.5z"/>',
    pause: '<rect class="f" x="6" y="4.5" width="4.5" height="15" rx="1.2"/><rect class="f" x="13.5" y="4.5" width="4.5" height="15" rx="1.2"/>',
    live: '<circle class="f" cx="12" cy="12" r="2.6"/><path d="M7.2 7.2a6.8 6.8 0 0 0 0 9.6M16.8 7.2a6.8 6.8 0 0 1 0 9.6M4.3 4.3a10.9 10.9 0 0 0 0 15.4M19.7 4.3a10.9 10.9 0 0 1 0 15.4"/>',
    rec: '<circle class="f" cx="12" cy="12" r="6"/>',
    vsr: '<path d="M10.5 4l2 5.5L18 11.5l-5.5 2L10.5 19l-2-5.5L3 11.5l5.5-2z"/><path d="M19 3.5v4M17 5.5h4M19 16.5v3M17.5 18h3"/>',
    vsroff: '<path d="M10.5 4l2 5.5L18 11.5l-5.5 2L10.5 19l-2-5.5L3 11.5l5.5-2z" opacity=".5"/><path d="M4 4l16 16"/>',
    scene: '<path d="M12 3l9 5-9 5-9-5z"/><path d="M3 12.5l9 5 9-5M3 17l9 5 9-5"/>',
    channel: '<rect x="3" y="5" width="18" height="12" rx="2"/><path d="M8 21h8M12 17v4"/>',
    grid: '<rect x="3.5" y="3.5" width="7" height="7" rx="1.5"/><rect x="13.5" y="3.5" width="7" height="7" rx="1.5"/><rect x="3.5" y="13.5" width="7" height="7" rx="1.5"/><rect x="13.5" y="13.5" width="7" height="7" rx="1.5"/>',
    full: '<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>',
    menu: '<path d="M4 6h16M4 12h16M4 18h16"/>',
    back: '<path d="M15 5l-7 7 7 7"/>',
    chev: '<path d="M9 5l7 7-7 7"/>', down: '<path d="M5 9l7 7 7-7"/>', up: '<path d="M5 15l7-7 7 7"/>',
    check: '<path d="M4.5 12.5l5 5 10-11"/>', x: '<path d="M6 6l12 12M18 6L6 18"/>', plus: '<path d="M12 5v14M5 12h14"/>',
    warn: '<path d="M12 3.5l10 17.5H2z"/><path d="M12 10v5M12 18v.2"/>',
    info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.2"/>',
    stop: '<rect class="f" x="5" y="5" width="14" height="14" rx="3"/>',
    power: '<path d="M12 3v9"/><path d="M6.3 6.8a8 8 0 1 0 11.4 0"/>',
    wifioff: '<path d="M2 8.8a15 15 0 0 1 4-2.4M22 8.8a15 15 0 0 0-8.5-3.7M5 12.5a10 10 0 0 1 3-1.8M19 12.5a10 10 0 0 0-4.5-2.4M8.5 16.2a5 5 0 0 1 7 0"/><path d="M12 20h.01M3 3l18 18"/>',
    refresh: '<path d="M20 11a8 8 0 0 0-14.5-4M4 4v4h4M4 13a8 8 0 0 0 14.5 4M20 20v-4h-4"/>',
    user: '<circle cx="12" cy="8" r="4"/><path d="M4 21c1-4 4-6 8-6s7 2 8 6"/>',
    phone: '<rect x="7" y="2.5" width="10" height="19" rx="2.5"/><path d="M11 18.5h2"/>',
    laptop: '<rect x="4.5" y="5" width="15" height="10" rx="1.5"/><path d="M2.5 19h19"/>',
    tv: '<rect x="2.5" y="4.5" width="19" height="12.5" rx="2"/><path d="M8 21h8M12 17v4"/>',
    chip: '<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2.5v3M15 2.5v3M9 18.5v3M15 18.5v3M2.5 9h3M2.5 15h3M18.5 9h3M18.5 15h3"/>',
    antenna: '<path d="M12 12v9M8 21h8"/><circle cx="12" cy="10" r="2"/><path d="M7.8 5.8a6 6 0 0 0 0 8.4M16.2 5.8a6 6 0 0 1 0 8.4M4.9 3a10 10 0 0 0 0 14M19.1 3a10 10 0 0 1 0 14"/>',
    folder: '<path d="M3 6.5A1.5 1.5 0 0 1 4.5 5H9l2 2.5h8.5A1.5 1.5 0 0 1 21 9v9.5a1.5 1.5 0 0 1-1.5 1.5h-15A1.5 1.5 0 0 1 3 18.5z"/>',
    sliders: '<path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="17" r="2"/>',
    qr: '<rect x="3.5" y="3.5" width="6.5" height="6.5" rx="1"/><rect x="14" y="3.5" width="6.5" height="6.5" rx="1"/><rect x="3.5" y="14" width="6.5" height="6.5" rx="1"/><path d="M14 14h3v3h-3zM20.5 14v.1M14 20.5h.1M17.5 20.5h3v-3"/>',
    copy: '<rect x="8.5" y="8.5" width="11.5" height="11.5" rx="2"/><path d="M15.5 8.5V5.5a2 2 0 0 0-2-2h-8a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h3"/>',
    pencil: '<path d="M4 20l1-4L16.5 4.5a2.1 2.1 0 0 1 3 3L8 19z"/>',
    trash: '<path d="M4 7h16M9 7V4.5h6V7M6.5 7l1 13h9l1-13"/>',
    lock: '<rect x="5" y="10.5" width="14" height="10" rx="2"/><path d="M8 10.5V8a4 4 0 0 1 8 0v2.5"/>',
    shield: '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>',
    clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    bolt: '<path d="M13 2.5L4.5 13.5H11l-1 8 8.5-11H12z"/>',
    skip: '<path d="M5 5l9 7-9 7zM17 5v14"/>',
    cc: '<rect x="3" y="5" width="18" height="14" rx="2.5"/><path d="M10 10.2a2.5 2.5 0 1 0 0 3.6M17 10.2a2.5 2.5 0 1 0 0 3.6"/>',
    drag: '<path d="M9 6h.01M15 6h.01M9 12h.01M15 12h.01M9 18h.01M15 18h.01" stroke-width="3"/>',
    eye: '<path d="M2 12s3.5-6.5 10-6.5S22 12 22 12s-3.5 6.5-10 6.5S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    home: '<path d="M4 11l8-7 8 7v9h-5v-6H9v6H4z"/>',
    mark: '<path d="M3 17C6 6 14 4 21 10" stroke-width="2.4"/><circle class="f" cx="19" cy="15.5" r="3.2"/><path d="M3 17l3.5-1.5" opacity="0"/>'
  };

  function inject() {
    var defs = Object.keys(ICONS).map(function (k) { return '<symbol id="i-' + k + '" viewBox="0 0 24 24">' + ICONS[k] + '</symbol>'; }).join('');
    var s = document.createElement('div');
    s.style.cssText = 'position:absolute;width:0;height:0;overflow:hidden';
    s.innerHTML = '<svg xmlns="http://www.w3.org/2000/svg" aria-hidden="true">' + defs + '</svg>';
    document.body.insertBefore(s, document.body.firstChild);
    [].forEach.call(document.querySelectorAll('i[data-i]'), function (el) {
      var cls = 'i' + (el.dataset.c ? ' ' + el.dataset.c : '');
      var svg = '<svg class="' + cls + '" aria-hidden="true"><use href="#i-' + el.dataset.i + '"/></svg>';
      var t = document.createElement('span'); t.innerHTML = svg; el.replaceWith(t.firstChild);
    });
  }

  function params() {
    var q = new URLSearchParams(location.search), b = document.body;
    q.forEach(function (v, k) { if (k === 'tv') document.documentElement.classList.add('ab-tv'); else if (k !== 'focus') b.dataset[k] = v; });
    if (b.dataset.vsr) {
      var lbl = { on: 'VSR on', reduced: 'VSR lite', warming: 'Sharpening…', busy: 'Raw: GPU busy', off: 'VSR off', unavailable: 'VSR unavailable' };
      [].forEach.call(document.querySelectorAll('.vsr'), function (el) {
        el.dataset.s = b.dataset.vsr;
        var l = el.querySelector('.lbl'); if (l) l.textContent = lbl[b.dataset.vsr] || l.textContent;
        var ic = el.querySelector('use'); if (ic) ic.setAttribute('href', b.dataset.vsr === 'unavailable' || b.dataset.vsr === 'off' ? '#i-vsroff' : '#i-vsr');
        if (b.dataset.vsrlabel) el.classList.add('show');
      });
    }
    if (q.get('focus')) { var f = document.getElementById(q.get('focus')); if (f) f.classList.add('is-focus'); }
    var d = document.querySelector('details.setup'); if (d && b.dataset.setup === 'open') d.open = true;
  }

  function player() {
    var b = document.body; if (!b.classList.contains('viewer')) return;
    var t, pinned = b.dataset.controls === 'show' || b.dataset.controls === 'hide' || b.dataset.controls === 'pinned';
    function show() { if (b.dataset.controls === 'hide' && pinned) return; b.dataset.controls = 'show'; clearTimeout(t);
      if (!pinned) t = setTimeout(function () { if (!b.dataset.menu) b.dataset.controls = 'hide'; }, parseInt(getComputedStyle(b).getPropertyValue('--ab-autohide')) || 3000); }
    if (!b.dataset.controls) b.dataset.controls = 'show';
    if (!pinned) { show(); ['pointermove', 'keydown', 'touchstart', 'click'].forEach(function (e) { addEventListener(e, show, { passive: true }); }); }
    document.addEventListener('click', function (e) {
      var m = e.target.closest('[data-menu-open]');
      if (m) { b.dataset.menu = b.dataset.menu === m.dataset.menuOpen ? '' : m.dataset.menuOpen; if (!b.dataset.menu) delete b.dataset.menu; e.stopPropagation(); }
      else if (!e.target.closest('.menu, .drawer') && b.dataset.menu) delete b.dataset.menu;
    });
    var pp = document.getElementById('pp'); if (pp) pp.addEventListener('click', function () { var u = pp.querySelector('use'); var p = pp.getAttribute('aria-pressed') !== 'true'; pp.setAttribute('aria-pressed', p); u.setAttribute('href', p ? '#i-play' : '#i-pause'); });
  }

  // D-pad demo: arrow keys move focus to the nearest focusable in that direction (what the TV shell's spatial nav does).
  function dpad() {
    addEventListener('keydown', function (e) {
      var dir = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key]; if (!dir) return;
      var all = [].filter.call(document.querySelectorAll('.fx'), function (el) { return el.offsetParent !== null; });
      var cur = document.activeElement && document.activeElement.classList.contains('fx') ? document.activeElement : null;
      if (!cur) { var d = all[0]; if (d) { d.focus(); e.preventDefault(); } return; }
      var r = cur.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2, best = null, bs = 1e12;
      all.forEach(function (el) { if (el === cur) return; var q = el.getBoundingClientRect(), x = q.left + q.width / 2 - cx, y = q.top + q.height / 2 - cy;
        var along = x * dir[0] + y * dir[1]; if (along <= 4) return; var off = Math.abs(x * dir[1]) + Math.abs(y * dir[0]); var s = along + off * 2.2; if (s < bs) { bs = s; best = el; } });
      if (best) { best.focus(); e.preventDefault(); }
    });
  }

  // Decorative QR placeholder (NOT scannable): deterministic modules + three finder squares.
  function qr() {
    [].forEach.call(document.querySelectorAll('.qr'), function (el) {
      var n = 25, s = 1, out = '', seed = 7;
      function rnd() { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed / 0x7fffffff; }
      function finder(x, y) { return '<rect x="' + x + '" y="' + y + '" width="7" height="7" fill="#000"/><rect x="' + (x + 1) + '" y="' + (y + 1) + '" width="5" height="5" fill="#fff"/><rect x="' + (x + 2) + '" y="' + (y + 2) + '" width="3" height="3" fill="#000"/>'; }
      for (var y = 0; y < n; y++) for (var x = 0; x < n; x++) {
        var inF = (x < 8 && y < 8) || (x > n - 9 && y < 8) || (x < 8 && y > n - 9);
        if (!inF && rnd() > .5) out += '<rect x="' + x + '" y="' + y + '" width="1" height="1" fill="#000"/>';
      }
      el.innerHTML = '<svg viewBox="-1 -1 ' + (n + 2) + ' ' + (n + 2) + '" shape-rendering="crispEdges"><rect x="-1" y="-1" width="' + (n + 2) + '" height="' + (n + 2) + '" fill="#fff"/>' + out + finder(0, 0) + finder(n - 7, 0) + finder(0, n - 7) + '</svg>';
    });
  }

  document.addEventListener('DOMContentLoaded', function () { inject(); params(); player(); dpad(); qr(); });
})();
