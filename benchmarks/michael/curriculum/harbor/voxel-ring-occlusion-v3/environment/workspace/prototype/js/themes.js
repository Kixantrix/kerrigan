/*
 * The four systems. A theme is a palette plus a few scalar knobs; there is no
 * per-theme rendering code anywhere in the engine.
 */
(function (global) {
  'use strict';
  var V = global.Voxel = global.Voxel || {};
  var mix = V.mix;

  // ------------------------------------------------------------------
  // Themes
  // ------------------------------------------------------------------
  //
  // Every theme drives the same engine. A theme is a palette plus a handful of
  // scalar knobs; there is no per-theme rendering code anywhere.

  var THEMES = [
    {
      id: 'lumina',
      name: 'Lumina Prime',
      blurb: 'Warm, calm and earthy. A quiet settlement under a peach sun.',
      sunCore: 0xffe6bd,
      sunMid: 0xffb066,
      sunGlow: 0xff8a3d,
      orbit: 0x6b5a4e,
      orbitAlpha: 0.30,
      hues: [0xe8a87c, 0xc97f72, 0xd9be96, 0x6fa89e, 0x7c89a8, 0x9e7ba0, 0xd9a85f, 0x8fae7c],
      coolTint: 0x5a6a9a,
      atmos: [0xffc9a0, 0xffd9b8, 0xa8c4d8, 0xffb890],
      starTints: [0xdfe6f2, 0xffd9a8, 0xffc9a0, 0xb8cfe0],
      beltColor: 0x6a5f5a,
      cityLight: 0xffcf8a,
      bandScale: 1.7,
      events: ['comet', 'twinkle', 'satellite', 'flare']
    },
    {
      id: 'tidalis',
      name: 'Tidalis',
      blurb: 'Cool and serene. Water world with soft auroras and a ringed giant.',
      sunCore: 0xdff6ee,
      sunMid: 0x7fe0cc,
      sunGlow: 0x2f9c8c,
      orbit: 0x3f6a70,
      orbitAlpha: 0.32,
      hues: [0x63c6bc, 0x3e86a0, 0x86d9b0, 0xafd8e0, 0x5c6fa8, 0xa88fd0, 0xd89a82, 0x4fb0d8],
      coolTint: 0x2f5a8a,
      atmos: [0x7cf0d8, 0x9ad8ff, 0x7ce0a8, 0xa8c0ff],
      starTints: [0xd8e8f2, 0x9fe8dc, 0xc0d8ff, 0xe8f2ff],
      beltColor: 0x4a5a66,
      cityLight: 0xbdf2ff,
      bandScale: 1.9,
      events: ['comet', 'aurora', 'twinkle', 'moonTransit']
    },
    {
      id: 'duskreef',
      name: 'Dusk Reef',
      blurb: 'Vibrant and cozy. Life among the rocks, plenty of little details.',
      sunCore: 0xffe2b0,
      sunMid: 0xff9e63,
      sunGlow: 0xd85f3a,
      orbit: 0x6a4f60,
      orbitAlpha: 0.34,
      hues: [0x9fc47e, 0xcf8a63, 0x8e6a9e, 0xd8c08e, 0xc9707f, 0x5f9e9a, 0xe0b45c, 0x7f8fc4],
      coolTint: 0x5a4a8a,
      atmos: [0xffb488, 0xc9a0ff, 0xa8e0a0, 0xffa0b8],
      starTints: [0xe6dcf2, 0xffd0a8, 0xd8b0ff, 0xc8e8b8],
      beltColor: 0x6b5a5f,
      cityLight: 0xffd08a,
      bandScale: 2.1,
      events: ['comet', 'ship', 'twinkle', 'shootingStar']
    },
    {
      id: 'velora',
      name: 'Velora',
      blurb: 'Minimal and mysterious. Crystalline geology under a violet sky.',
      sunCore: 0xf2e2ff,
      sunMid: 0xc79aff,
      sunGlow: 0x8a4fd8,
      orbit: 0x54507a,
      orbitAlpha: 0.30,
      hues: [0xa98cd8, 0xbfd4ee, 0xcfa0d8, 0x6a6aa0, 0x7fc4d8, 0x8fa8e0, 0xe0a8c0, 0x9fd8c4],
      coolTint: 0x4a5aa0,
      atmos: [0xc8a8ff, 0xa8c8ff, 0xe0c0ff, 0x90b8ff],
      starTints: [0xe8e2f2, 0xd0b8ff, 0xbcd4ff, 0xf2ecff],
      beltColor: 0x585a72,
      cityLight: 0xd8c0ff,
      bandScale: 1.6,
      events: ['starPulse', 'iceDrift', 'comet', 'flare']
    }
  ];

  /*
   * A planet is one hue in a handful of shades, not a scatter across the whole
   * theme palette. That is what makes the reference art read as a single
   * material carved into terrain rather than as noise.
   */
  /*
   * A world is one hue in a handful of shades. The shades are not pure
   * lightness steps: shadows drift toward the theme's cool tint and highlights
   * toward its starlight, which gives each body a temperature gradient instead
   * of a flat tint ramp. That is most of what makes a single-hue planet read as
   * lit rather than coloured in.
   */
  function hueRamp(hue, coolTint, warmTint) {
    return [
      mix(mix(hue, coolTint, 0.30), 0x0b0b14, 0.56),
      mix(mix(hue, coolTint, 0.14), 0x0b0b14, 0.28),
      hue,
      mix(mix(hue, warmTint, 0.14), 0xffffff, 0.16),
      mix(mix(hue, warmTint, 0.28), 0xffffff, 0.36)
    ];
  }

  function themeById(id) {
    for (var i = 0; i < THEMES.length; i++) if (THEMES[i].id === id) return THEMES[i];
    return THEMES[0];
  }


  
V.THEMES = THEMES; V.themeById = themeById; V.hueRamp = hueRamp;
})(typeof window !== 'undefined' ? window : this);



