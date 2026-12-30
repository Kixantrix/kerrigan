/*
 * Ambient events on a deterministic schedule derived from the clock.
 *
 * Nothing polls. The wallpaper asks when the next event starts, sleeps until
 * then, animates for a few seconds and goes dormant again.
 */
(function (global) {
  'use strict';
  var V = global.Voxel = global.Voxel || {};
  var hashInt = V.hashInt, hash01 = V.hash01;

  // ------------------------------------------------------------------
  // Ambient events
  // ------------------------------------------------------------------
  //
  // Events live on a deterministic schedule derived from the clock. Nothing
  // polls: the wallpaper computes the next event start once, sleeps until
  // then, animates for a few seconds and goes dormant again. If the screen is
  // off when an event fires, it simply never runs.

  var SLOT_MS = 75000;     // one candidate window per 75s
  var EVENT_MS = 7000;
  var EVENT_CHANCE = 0.34;

  function eventForSlot(theme, slot) {
    var h = hashInt(slot ^ 0x9e3779b9);
    if (hash01(h) > EVENT_CHANCE) return null;
    var kinds = theme.events;
    var startIn = hash01(hashInt(h ^ 0x51)) * (SLOT_MS - EVENT_MS);
    return {
      kind: kinds[(h >>> 11) % kinds.length],
      startMs: slot * SLOT_MS + startIn,
      durationMs: EVENT_MS,
      seed: h | 0
    };
  }

  function activeEvent(theme, timeMs) {
    var slot = Math.floor(timeMs / SLOT_MS);
    for (var d = -1; d <= 0; d++) {
      var ev = eventForSlot(theme, slot + d);
      if (!ev) continue;
      var p = (timeMs - ev.startMs) / ev.durationMs;
      if (p >= 0 && p <= 1) { ev.progress = p; return ev; }
    }
    return null;
  }

  // Next event start strictly after timeMs. Drives the single delayed wake-up.
  function nextEventStart(theme, timeMs) {
    var slot = Math.floor(timeMs / SLOT_MS);
    for (var i = 0; i < 64; i++) {
      var ev = eventForSlot(theme, slot + i);
      if (ev && ev.startMs > timeMs) return ev.startMs;
    }
    return timeMs + SLOT_MS * 64;
  }


  
V.SLOT_MS = SLOT_MS; V.EVENT_MS = EVENT_MS;
  V.eventForSlot = eventForSlot; V.activeEvent = activeEvent; V.nextEventStart = nextEventStart;
})(typeof window !== 'undefined' ? window : this);
